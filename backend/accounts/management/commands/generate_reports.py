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


def load_goalsheet(user):
    try:
        if not user.goalsheet_file:
            return ""

        with user.goalsheet_file.open("r") as f:
            content = f.read()

        if isinstance(content, bytes):
            content = content.decode("utf-8")

        return content

    except Exception as e:
        return ""


def load_profile_history(user, month_id):
    import os
    import json

    path = os.path.join(
        "media/profile_history",
        str(user.user.id),
        f"{month_id}.json"
    )

    if not os.path.exists(path):
        return []

    try:
        with open(path, "r") as f:
            data = json.load(f)
        return data.get("entries", [])
    except:
        return []

class Command(BaseCommand):
    help = "Generate daily, weekly, and monthly reports"

    def handle(self, *args, **kwargs):

        now = timezone.localtime()
        today = now.date()

        self.stdout.write(f"\n🚀 Report Job for {today}\n")

        users = UserProfile.objects.all()

        for user in users:
            user_id = user.user.id
            self.stdout.write(f"\n👤 Processing → {user.user.username}")

            # =========================================
            # 🟢 DAILY REPORT (journal-based)
            # =========================================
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

            # =========================================
            # 🟡 WEEKLY REPORT (calendar-based + month-based storage)
            # =========================================
            if today.weekday() == 0:  # Monday

                last_week_start = today - timedelta(days=7)
                week_id = last_week_start.strftime("%Y-W%W")

                # 🔥 Use week_start month (IMPORTANT)
                month_id = last_week_start.strftime("%Y-%m")

                weekly_json_path = os.path.join(
                    "media/reports",
                    str(user_id),
                    "weekly",
                    f"{week_id}.json"
                )

                existing = Report.objects.filter(
                    user=user,
                    report_type="weekly",
                    reference_date=last_week_start
                ).exists()

                if not existing and os.path.exists(weekly_json_path):

                    self.stdout.write(f"📊 Generating weekly → {week_id}")

                    try:
                        with open(weekly_json_path, "r") as f:
                            data = json.load(f)

                        entries = data.get("entries", [])

                        # Missing dates calculation
                        existing_dates = set(e["date"] for e in entries)

                        week_dates = [
                            (last_week_start + timedelta(days=i)).strftime("%Y-%m-%d")
                            for i in range(7)
                        ]

                        missing_dates = [
                            d for d in week_dates if d not in existing_dates
                        ]

                        weekly_text = generate_weekly_report(
                            entries,
                            missing_dates=missing_dates
                        )

                        # =========================================
                        # 📁 MONTH-BASED WEEKLY STORAGE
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
                            reference_date=last_week_start,
                            file_path=weekly_file_path,
                            status="final"
                        )

                        self.stdout.write("✅ Weekly report generated")

                        # =========================================
                        # 🧠 NEW: WEEKLY SUMMARY GENERATION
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
                        # 📁 SAVE SUMMARY IN MONTHLY FOLDER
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
                    self.stdout.write("⏭️ Weekly already exists or no data")

            # =========================================
            # 🔴 MONTHLY REPORT (calendar-based)
            # =========================================
            # =========================================
            # 🔴 MONTHLY REPORT (calendar-based + summary-driven)
            # =========================================
            next_day = today + timedelta(days=1)

            if next_day.month != today.month:  # last day of month

                month_id = today.strftime("%Y-%m")
                month_start = today.replace(day=1)

                existing = Report.objects.filter(
                    user=user,
                    report_type="monthly",
                    reference_date=month_start
                ).exists()

                if not existing:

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

                                # =========================================
                                # 🔥 LLM CALL (NOW USING SUMMARIES)
                                # =========================================
                                goalsheet_text = load_goalsheet(user)
                                history = load_profile_history(user, month_id)

                                monthly_text = generate_monthly_report(
                                    weekly_summaries,
                                    goalsheet_text,
                                    user.personal_info or {},
                                    history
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