from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import os
import json

from accounts.models import UserProfile, Blog, Report
from accounts.views import (
    process_journal_and_generate_report,
    generate_monthly_report
)


class Command(BaseCommand):
    help = "Generate daily and monthly reports"

    def handle(self, *args, **kwargs):

        now = timezone.localtime()
        today = now.date()

        self.stdout.write(f"\n🚀 Report Job for {today}\n")

        users = UserProfile.objects.all()

        for user in users:

            user_id = user.user.id
            self.stdout.write(f"\n👤 Processing → {user.user.username}")

            # ==================================================
            # 🟢 DAILY REPORT (REAL-TIME)
            # ==================================================
            journal = Blog.objects.filter(
                user=user,
                created_at__date=today
            ).order_by("-created_at").first()

            if journal:
                try:
                    with journal.content_file.open("r") as f:
                        journal_text = f.read()

                    if isinstance(journal_text, bytes):
                        journal_text = journal_text.decode("utf-8")

                    process_journal_and_generate_report(user, journal_text)
                    self.stdout.write("✅ Daily report generated")

                except Exception as e:
                    self.stdout.write(f"❌ Daily error: {e}")
            else:
                self.stdout.write("⚠️ No journal today")

            # ==================================================
            # 🔴 MONTHLY REPORT (FROM DAILY JSON)
            # ==================================================
            next_day = today + timedelta(days=1)

            if next_day.month != today.month:  # last day of month

                year = today.strftime("%Y")
                month_id = today.strftime("%Y-%m")
                month_start = today.replace(day=1)

                exists = Report.objects.filter(
                    user=user,
                    report_type="monthly",
                    reference_date=month_start
                ).exists()

                if not exists:

                    self.stdout.write(f"📊 Generating monthly → {month_id}")

                    try:
                        # =========================================
                        # 📁 LOAD DAILY JSON
                        # =========================================
                        daily_json_dir = os.path.join(
                            "media/reports",
                            str(user_id),
                            year,
                            month_id,
                            "daily",
                            "json"
                        )

                        if not os.path.exists(daily_json_dir):
                            self.stdout.write("⚠️ No daily JSON folder → skipping monthly")
                            continue

                        daily_entries = []

                        for file in sorted(os.listdir(daily_json_dir)):
                            if file.endswith(".json"):
                                with open(os.path.join(daily_json_dir, file), "r") as f:
                                    daily_entries.append(json.load(f))
                        entry_count = len(daily_entries)
                        low_data = entry_count < 10
                        if not daily_entries:
                            self.stdout.write("⚠️ No daily entries → skipping monthly")
                            continue

                        self.stdout.write(f"📊 Found {len(daily_entries)} daily entries")

                        # =========================================
                        # 🧠 GENERATE MONTHLY REPORT
                        # =========================================
                        monthly_text = generate_monthly_report(
                            daily_entries,
                            user.goalsheet_file.path if user.goalsheet_file else "",
                            user.personal_info or {},
                            [],
                            entry_count=entry_count   # 🔥 THIS IS THE KEY
                        )

                        # =========================================
                        # 💾 SAVE REPORT
                        # =========================================
                        monthly_dir = os.path.join(
                            "media/reports",
                            str(user_id),
                            year,
                            month_id,
                            "monthly"
                        )
                        os.makedirs(monthly_dir, exist_ok=True)

                        monthly_file_path = os.path.join(
                            monthly_dir,
                            f"{month_id}.txt"
                        )

                        with open(monthly_file_path, "w", encoding="utf-8") as f:
                            f.write(monthly_text)

                        Report.objects.create(
                            user=user,
                            report_type="monthly",
                            reference_date=month_start,
                            file_path=monthly_file_path,
                            status="final"
                        )

                        self.stdout.write("✅ Monthly generated (from daily JSON)")

                    except Exception as e:
                        self.stdout.write(f"❌ Monthly error: {e}")

                else:
                    self.stdout.write("⏭️ Monthly already exists")