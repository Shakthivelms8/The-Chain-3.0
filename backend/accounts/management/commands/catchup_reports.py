from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, datetime
import os
import json

from accounts.models import UserProfile, Blog, Report
from accounts.views import (
    process_journal_and_generate_report,
    generate_weekly_report,
    generate_monthly_report
)


class Command(BaseCommand):
    help = "Catch up missed daily, weekly, and monthly reports"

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
                # 🟢 DAILY REPORT (existing logic)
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
                # 🟡 WEEKLY REPORT (NEW)
                # ==================================================
                # =========================================
                # 🟡 WEEKLY REPORT (ALIGNED WITH CATCHUP)
                # =========================================
                next_day = today + timedelta(days=1)
                is_month_end = next_day.month != today.month

                if today.weekday() == 0 or is_month_end:

                    # Decide week source
                    if today.weekday() == 0:
                        # Monday → generate LAST week
                        week_start = today - timedelta(days=7)
                    else:
                        # Month-end → generate CURRENT week
                        week_start = today - timedelta(days=today.weekday())

                    week_id = week_start.strftime("%Y-W%W")
                    month_id = week_start.strftime("%Y-%m")

                    weekly_exists = Report.objects.filter(
                        user=user,
                        report_type="weekly",
                        reference_date=week_start
                    ).exists()

                    if not weekly_exists:

                        weekly_json_path = os.path.join(
                            "media/reports",
                            str(user_id),
                            month_id,
                            "weekly",
                            f"{week_id}.json"
                        )

                        if os.path.exists(weekly_json_path):
                            try:
                                self.stdout.write(f"📊 Generating weekly → {week_id}")

                                with open(weekly_json_path, "r") as f:
                                    data = json.load(f)

                                entries = data.get("entries", [])

                                existing_dates = set(e["date"] for e in entries)

                                week_dates = [
                                    (week_start + timedelta(days=i)).strftime("%Y-%m-%d")
                                    for i in range(7)
                                ]

                                missing_dates = [
                                    d for d in week_dates if d not in existing_dates
                                ]

                                # ✅ FIXED FUNCTION CALL
                                weekly_text = generate_weekly_report(
                                    entries,
                                    user.goalsheet_file.path if user.goalsheet_file else "",
                                    user.personal_info or {},
                                    missing_dates=missing_dates
                                )

                                # =========================================
                                # 📁 SAVE WEEKLY REPORT
                                # =========================================
                                weekly_dir = os.path.join(
                                    "media/reports",
                                    str(user_id),
                                    month_id,
                                    "weekly"
                                )
                                os.makedirs(weekly_dir, exist_ok=True)

                                weekly_file_path = os.path.join(
                                    weekly_dir,
                                    f"{week_id}.txt"
                                )

                                with open(weekly_file_path, "w", encoding="utf-8") as f:
                                    f.write(weekly_text)

                                Report.objects.create(
                                    user=user,
                                    report_type="weekly",
                                    reference_date=week_start,
                                    file_path=weekly_file_path,
                                    status="final"
                                )

                                self.stdout.write("✅ Weekly report generated")

                                # =========================================
                                # 🧠 WEEKLY SUMMARY (same as catchup)
                                # =========================================
                                from collections import Counter

                                emotions = []
                                energy_levels = []
                                topics = []

                                for entry in entries:
                                    analysis = entry.get("analysis", {})
                                    emotions.append(analysis.get("emotion"))
                                    energy_levels.append(analysis.get("energy_level"))
                                    topics.extend(analysis.get("topics", []))

                                def most_common(lst):
                                    return Counter([x for x in lst if x]).most_common(1)[0][0] if lst else "unknown"

                                summary_data = {
                                    "week": week_id,
                                    "entry_count": len(entries),
                                    "dominant_emotion": most_common(emotions),
                                    "dominant_energy": most_common(energy_levels),
                                    "top_topics": list(set(topics))[:5]
                                }

                                # =========================================
                                # 📁 SAVE SUMMARY
                                # =========================================
                                monthly_dir = os.path.join(
                                    "media/reports",
                                    str(user_id),
                                    month_id,
                                    "monthly"
                                )
                                os.makedirs(monthly_dir, exist_ok=True)

                                summary_path = os.path.join(
                                    monthly_dir,
                                    f"{week_id}_summary.json"
                                )

                                with open(summary_path, "w", encoding="utf-8") as f:
                                    json.dump(summary_data, f, indent=2)

                                self.stdout.write("✅ Weekly summary generated")

                            except Exception as e:
                                self.stdout.write(f"❌ Weekly error: {e}")

                        else:
                            self.stdout.write("⚠️ Weekly JSON missing → skipping")

                    else:
                        self.stdout.write("⏭️ Weekly already exists")

                # ==================================================
                # 🔴 MONTHLY REPORT (NEW)
                # ==================================================
                # ==================================================
                # 🔴 MONTHLY REPORT (catchup + summary-driven)
                # ==================================================
                next_day = current_date + timedelta(days=1)

                if next_day.month != current_date.month:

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
                            # 📁 LOAD WEEKLY SUMMARIES FROM MONTH FOLDER
                            # =========================================
                            monthly_dir = os.path.join(
                                "media/reports",
                                str(user_id),
                                month_id,
                                "monthly"
                            )

                            if not os.path.exists(monthly_dir):
                                self.stdout.write("⚠️ No monthly summaries folder → skipping")
                            else:

                                weekly_summaries = []

                                for file in os.listdir(monthly_dir):
                                    if file.endswith("_summary.json"):
                                        with open(os.path.join(monthly_dir, file), "r") as f:
                                            weekly_summaries.append(json.load(f))

                                if not weekly_summaries:
                                    self.stdout.write("⚠️ No summaries found → skipping monthly")
                                else:

                                    self.stdout.write(f"📊 Found {len(weekly_summaries)} weekly summaries")

                                    monthly_text = generate_monthly_report(
                                        weekly_summaries,
                                        user.goalsheet_file.path if user.goalsheet_file else "",
                                        user.personal_info or {},
                                        []
                                    )

                                    # =========================================
                                    # 💾 SAVE REPORT (MONTH FOLDER)
                                    # =========================================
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

                                    self.stdout.write("✅ Monthly generated (from summaries)")

                        except Exception as e:
                            self.stdout.write(f"❌ Monthly error: {e}")

                    else:
                        self.stdout.write("⏭️ Monthly already exists")

                current_date += timedelta(days=1)

        self.stdout.write("\n🎉 Catch-up complete\n")