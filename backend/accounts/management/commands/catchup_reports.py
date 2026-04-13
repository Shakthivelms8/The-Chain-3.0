from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, datetime
import os
import json

from accounts.models import UserProfile, Blog, Report
from accounts.views import (
    process_journal_and_generate_report,
    generate_monthly_report
)


class Command(BaseCommand):
    help = "Catch up missed daily and monthly reports"

    def handle(self, *args, **kwargs):

        today = timezone.localtime().date()
        yesterday = today - timedelta(days=1)

        self.stdout.write(f"\n🔄 Catch-up job up to {yesterday}\n")

        users = UserProfile.objects.all()

        for user in users:

            user_id = user.user.id
            self.stdout.write(f"\n👤 User → {user.user.username}")

            first_journal = Blog.objects.filter(user=user).order_by("created_at").first()

            if not first_journal:
                self.stdout.write("⚠️ No journals at all → skipping")
                continue

            start_date = first_journal.created_at.date()

            if start_date > yesterday:
                self.stdout.write("⏭️ No missing days")
                continue

            current_date = start_date

            while current_date <= yesterday:

                self.stdout.write(f"➡️ Checking {current_date}")

                # ==================================================
                # 🟢 DAILY REPORT
                # ==================================================
                exists = Report.objects.filter(
                    user=user,
                    report_type="daily",
                    reference_date=current_date
                ).exists()

                if not exists:

                    start_dt = timezone.make_aware(
                        datetime.combine(current_date, datetime.min.time())
                    )
                    end_dt = start_dt + timedelta(days=1)

                    journal = Blog.objects.filter(
                        user=user,
                        created_at__gte=start_dt,
                        created_at__lt=end_dt
                    ).order_by("-created_at").first()

                    if journal:
                        try:
                            with journal.content_file.open("r") as f:
                                journal_text = f.read()

                            if isinstance(journal_text, bytes):
                                journal_text = journal_text.decode("utf-8")

                            # 🔥 Simulate date
                            original_now = timezone.now
                            timezone.now = lambda: timezone.make_aware(
                                datetime.combine(current_date, datetime.min.time())
                            )

                            process_journal_and_generate_report(user, journal_text)

                            timezone.now = original_now

                            self.stdout.write("✅ Daily backfilled")

                        except Exception as e:
                            self.stdout.write(f"❌ Daily error: {e}")
                    else:
                        self.stdout.write("⚠️ No journal → skipping daily")
                else:
                    self.stdout.write("⏭️ Daily already exists")

                # ==================================================
                # 🔴 MONTHLY REPORT (FROM DAILY JSON + YEAR LAYER)
                # ==================================================
                next_day = current_date + timedelta(days=1)

                if next_day.month != current_date.month:

                    year = current_date.strftime("%Y")          # 🆕 YEAR
                    month_id = current_date.strftime("%Y-%m")
                    month_start = current_date.replace(day=1)

                    monthly_exists = Report.objects.filter(
                        user=user,
                        report_type="monthly",
                        reference_date=month_start
                    ).exists()

                    if not monthly_exists:

                        self.stdout.write(f"📊 Generating monthly → {month_id}")

                        try:
                            # =========================================
                            # 📁 LOAD DAILY JSON (WITH YEAR)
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
                                current_date += timedelta(days=1)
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
                                current_date += timedelta(days=1)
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
                            # 💾 SAVE REPORT (WITH YEAR)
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

                current_date += timedelta(days=1)

        self.stdout.write("\n🎉 Catch-up complete\n")