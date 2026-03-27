import os
from datetime import timedelta
from django.utils import timezone

from accounts.models import Report
from accounts.views import process_journal_and_generate_report
from accounts.llm_processor import BASE_REPORT_PATH

import os
from datetime import timedelta
from django.utils import timezone
from django.core.files.base import ContentFile

from accounts.models import Blog, Report
from accounts.views import process_journal_and_generate_report
from accounts.llm_processor import BASE_REPORT_PATH


# def simulate_reports(user_profile, days=7):
#     """
#     Clean simulation with minimal but useful logs
#     """

#     print(f"\n🚀 Simulation: {days} days\n")

#     base_date = timezone.now().date()
#     user_id = user_profile.user.id

#     for i in range(days):
#         simulated_date = base_date - timedelta(days=(days - i - 1))

#         # 🧠 Fake journal
#         journal_text = f"Simulation Day {i+1} | Date: {simulated_date}"

#         original_now = timezone.now

#         try:
#             timezone.now = lambda: timezone.datetime.combine(
#                 simulated_date,
#                 timezone.datetime.min.time(),
#                 tzinfo=timezone.get_current_timezone()
#             )

#             result = process_journal_and_generate_report(user_profile, journal_text)

#         except Exception as e:
#             print(f"❌ ERROR on {simulated_date}: {e}")

#         finally:
#             timezone.now = original_now

#         # 📊 Weekly JSON status (compact)
#         week_id = simulated_date.strftime("%Y-W%U")
#         weekly_json_path = os.path.join(
#             BASE_REPORT_PATH,
#             str(user_id),
#             "weekly",
#             f"{week_id}.json"
#         )

#         entries_count = "-"
#         if os.path.exists(weekly_json_path):
#             try:
#                 import json
#                 with open(weekly_json_path, "r") as f:
#                     data = json.load(f)
#                 entries_count = len(data.get("entries", []))
#             except:
#                 entries_count = "err"

#         print(f"DAY {i+1} | {simulated_date} | entries: {entries_count}")

#     # 🔍 FINAL VALIDATION
#     daily_count = Report.objects.filter(
#         user=user_profile,
#         report_type="daily"
#     ).count()

#     weekly_count = Report.objects.filter(
#         user=user_profile,
#         report_type="weekly"
#     ).count()

#     monthly_count = Report.objects.filter(
#         user=user_profile,
#         report_type="monthly"
#     ).count()

#     print("\n🔎 FINAL:")
#     print(f"Daily: {daily_count} | Weekly: {weekly_count} | Monthly: {monthly_count}")

#     print("\n✅ Done\n")




def simulate_journals(user_profile, days=3, generate_reports=False):
    """
    Creates past journals and optionally generates reports.
    Perfect for testing catchup.
    """

    print(f"\n🚀 Creating {days} days of journals\n")

    base_date = timezone.now().date()

    for i in range(days):
        simulated_date = base_date - timedelta(days=(days - i))

        journal_text = f"""
        Simulation Journal - Day {i+1}

        Date: {simulated_date}
        Mood: reflective
        Energy: moderate
        Thoughts: testing catchup system
        """

        # 🧠 Create Blog entry with correct timestamp
        blog = Blog.objects.create(
            user=user_profile,
            title=f"Simulated {simulated_date}"
        )

        # 📁 Save file
        filename = f"journal_{user_profile.user.username}_{simulated_date}.txt"
        blog.content_file.save(
            filename,
            ContentFile(journal_text)
        )

        # 🔥 Override created_at (VERY IMPORTANT)
        Blog.objects.filter(id=blog.id).update(
            created_at=timezone.datetime.combine(
                simulated_date,
                timezone.datetime.min.time(),
                tzinfo=timezone.get_current_timezone()
            )
        )

        print(f"📝 Created journal → {simulated_date}")

        # OPTIONAL: generate reports immediately
        if generate_reports:
            original_now = timezone.now
            try:
                timezone.now = lambda: timezone.datetime.combine(
                    simulated_date,
                    timezone.datetime.min.time(),
                    tzinfo=timezone.get_current_timezone()
                )

                process_journal_and_generate_report(user_profile, journal_text)

            finally:
                timezone.now = original_now

    print("\n✅ Journal simulation complete\n")