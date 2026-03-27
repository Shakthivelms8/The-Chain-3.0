from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile, Blog
from accounts.views import process_journal_and_generate_report


class Command(BaseCommand):
    help = "Generate daily reports for all users (today only)"

    def handle(self, *args, **kwargs):

        today = timezone.localtime().date()
        self.stdout.write(f"\n🚀 Daily Report Job for {today}\n")

        users = UserProfile.objects.all()

        for user in users:

            # Get today's latest journal
            journal = Blog.objects.filter(
                user=user,
                created_at__date=today
            ).order_by("-created_at").first()

            if not journal:
                self.stdout.write(f"⚠️ No journal today → {user.user.username}")
                continue

            try:
                with journal.content_file.open("r") as f:
                    journal_text = f.read()

                if isinstance(journal_text, bytes):
                    journal_text = journal_text.decode("utf-8")
                    
                process_journal_and_generate_report(user, journal_text)

                self.stdout.write(f"✅ Processed → {user.user.username}")

            except Exception as e:
                self.stdout.write(f"❌ Error → {user.user.username}: {e}")

        self.stdout.write("\n🎉 Daily job complete\n")