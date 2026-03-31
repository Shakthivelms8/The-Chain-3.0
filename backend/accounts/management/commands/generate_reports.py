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
            # 🟡 WEEKLY REPORT (calendar-based)
            # =========================================
            if today.weekday() == 0:  # Monday

                last_week_start = today - timedelta(days=7)
                week_id = last_week_start.strftime("%Y-W%W")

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

                        weekly_dir = os.path.join(
                            "media/reports", str(user_id), "weekly"
                        )
                        os.makedirs(weekly_dir, exist_ok=True)

                        weekly_file_path = os.path.join(
                            weekly_dir, f"{week_id}.txt"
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

                    except Exception as e:
                        self.stdout.write(f"❌ Weekly error: {e}")

                else:
                    self.stdout.write("⏭️ Weekly already exists or no data")

            # =========================================
            # 🔴 MONTHLY REPORT (calendar-based)
            # =========================================
            # =========================================
            # 🔴 MONTHLY REPORT (calendar-based + optimized)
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
                        # 🔥 LOAD WEEKLY JSON FILES
                        # =========================================
                        weekly_dir = os.path.join(
                            "media/reports", str(user_id), "weekly"
                        )

                        all_entries = []

                        if os.path.exists(weekly_dir):
                            for file in os.listdir(weekly_dir):
                                if file.endswith(".json"):
                                    with open(os.path.join(weekly_dir, file), "r") as f:
                                        data = json.load(f)
                                        all_entries.extend(data.get("entries", []))

                        # =========================================
                        # 🔥 FILTER CURRENT MONTH
                        # =========================================
                        current_month_entries = [
                            e for e in all_entries if e["date"].startswith(month_id)
                        ]

                        if not current_month_entries:
                            self.stdout.write("⚠️ No entries → skipping monthly")
                            continue

                        # =========================================
                        # 🔥 PYTHON AGGREGATION (TOKEN OPTIMIZED)
                        # =========================================
                        from collections import Counter

                        emotions = []
                        energy_levels = []
                        topics = []

                        for entry in current_month_entries:
                            analysis = entry.get("analysis", {})
                            emotions.append(analysis.get("emotion"))
                            energy_levels.append(analysis.get("energy_level"))
                            topics.extend(analysis.get("topics", []))

                        def most_common(lst):
                            return Counter([x for x in lst if x]).most_common(1)[0][0] if lst else "unknown"

                        aggregated_data = {
                            "entry_count": len(current_month_entries),
                            "dominant_emotion": most_common(emotions),
                            "dominant_energy": most_common(energy_levels),
                            "top_topics": list(set(topics))[:5]
                        }

                        self.stdout.write(f"📊 Aggregated: {aggregated_data}")

                        # =========================================
                        # 🔥 LLM CALL (LIGHTWEIGHT)
                        # =========================================
                        goalsheet_text = load_goalsheet(user)
                        history = load_profile_history(user, month_id)
                        monthly_text = generate_monthly_report(
                            [aggregated_data],
                            goalsheet_text,
                            user.personal_info or {},
                            history
                        )

                        # =========================================
                        # 💾 SAVE REPORT
                        # =========================================
                        monthly_dir = os.path.join(
                            "media/reports", str(user_id), "monthly"
                        )
                        os.makedirs(monthly_dir, exist_ok=True)

                        monthly_file_path = os.path.join(
                            monthly_dir, f"{month_id}.txt"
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

                        self.stdout.write("✅ Monthly report generated (optimized)")

                    except Exception as e:
                        self.stdout.write(f"❌ Monthly error: {e}")

                else:
                    self.stdout.write("⏭️ Monthly already exists")