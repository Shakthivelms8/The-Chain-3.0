from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, datetime

from accounts.models import UserProfile, Blog, Report
from accounts.views import process_journal_and_generate_report


class Command(BaseCommand):
    help = "Catch up missed daily reports"

    def handle(self, *args, **kwargs):

        today = timezone.localtime().date()
        yesterday = today - timedelta(days=1)

        self.stdout.write(f"\n🔄 Catch-up job up to {yesterday}\n")

        users = UserProfile.objects.all()

        for user in users:

            self.stdout.write(f"\n👤 User → {user.user.username}")

            # =========================================
            # 🔥 FIX: ALWAYS START FROM FIRST JOURNAL
            # (handles missing gaps correctly)
            # =========================================
            first_journal = Blog.objects.filter(user=user).order_by("created_at").first()

            if not first_journal:
                self.stdout.write("⚠️ No journals at all → skipping")
                continue

            start_date = first_journal.created_at.date()

            # 🔥 visibility
            if start_date > yesterday:
                self.stdout.write("⏭️ No missing days")
                continue

            current_date = start_date

            while current_date <= yesterday:

                self.stdout.write(f"➡️ Checking {current_date}")

                # Skip if report already exists
                exists = Report.objects.filter(
                    user=user,
                    report_type="daily",
                    reference_date=current_date
                ).exists()

                if exists:
                    self.stdout.write("⏭️ Already exists")
                    current_date += timedelta(days=1)
                    continue

                # =========================================
                # 🔥 TIMEZONE-SAFE JOURNAL FETCH
                # =========================================
                start_dt = timezone.make_aware(
                    datetime.combine(current_date, datetime.min.time())
                )
                end_dt = start_dt + timedelta(days=1)

                journal = Blog.objects.filter(
                    user=user,
                    created_at__gte=start_dt,
                    created_at__lt=end_dt
                ).order_by("-created_at").first()

                if not journal:
                    self.stdout.write("⚠️ No journal → skipping")
                    current_date += timedelta(days=1)
                    continue

                try:
                    # 📄 Read journal file
                    with journal.content_file.open("r") as f:
                        journal_text = f.read()

                    if isinstance(journal_text, bytes):
                        journal_text = journal_text.decode("utf-8")

                    # =========================================
                    # 🔥 Simulate correct date
                    # =========================================
                    original_now = timezone.now

                    timezone.now = lambda: timezone.make_aware(
                        datetime.combine(current_date, datetime.min.time())
                    )

                    process_journal_and_generate_report(user, journal_text)

                    timezone.now = original_now

                    self.stdout.write("✅ Backfilled")

                except Exception as e:
                    self.stdout.write(f"❌ Error: {e}")

                current_date += timedelta(days=1)

        self.stdout.write("\n🎉 Catch-up complete\n")