from datetime import timedelta, date
from django.utils import timezone
from django.core.files.base import ContentFile

from accounts.models import Blog
from accounts.views import process_journal_and_generate_report


def simulate_journals(user_profile, days=5, generate_reports=False):
    """
    Creates journals starting from March 31 (this week simulation)

    Example:
    Day 1 → March 31
    Day 2 → April 1
    Day 3 → April 2 ...
    """

    print(f"\n🚀 Creating {days} days of journals")
    print(f"🎯 Target user: {user_profile.user.username}\n")

    # 🔥 FIXED START DATE (March 31)
    start_date = date(2026, 3, 31)

    for i in range(days):
        simulated_date = start_date + timedelta(days=i)

        journal_text = f"""
Simulation Journal - Day {i+1}

Date: {simulated_date}
Mood: reflective
Energy: moderate
Thoughts: testing catchup system and delete pipeline
"""

        # ----------------------------
        # 🧠 CREATE BLOG
        # ----------------------------
        blog = Blog.objects.create(
            user=user_profile,
            title=f"Simulated Entry {simulated_date}"
        )

        # ----------------------------
        # 📁 SAVE FILE
        # ----------------------------
        filename = f"journal_{user_profile.user.username}_{simulated_date}.txt"

        blog.content_file.save(
            filename,
            ContentFile(journal_text.encode("utf-8"))
        )

        # ----------------------------
        # 🕒 FORCE DATE
        # ----------------------------
        Blog.objects.filter(id=blog.id).update(
            created_at=timezone.make_aware(
                timezone.datetime.combine(
                    simulated_date,
                    timezone.datetime.min.time()
                )
            )
        )

        print(f"📝 Created journal → {simulated_date}")

        # ----------------------------
        # ⚙️ GENERATE REPORT (OPTIONAL)
        # ----------------------------
        if generate_reports:
            print(f"⚙️ Generating report for → {simulated_date}")

            original_now = timezone.now

            try:
                timezone.now = lambda: timezone.make_aware(
                    timezone.datetime.combine(
                        simulated_date,
                        timezone.datetime.min.time()
                    )
                )

                process_journal_and_generate_report(
                    user_profile,
                    journal_text
                )

            except Exception as e:
                print(f"❌ Report generation failed: {e}")

            finally:
                timezone.now = original_now

    print("\n✅ Journal simulation complete\n")