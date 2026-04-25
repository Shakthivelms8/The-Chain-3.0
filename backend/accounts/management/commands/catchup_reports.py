from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, datetime
import json

from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

from accounts.models import UserProfile, Blog, Report
from accounts.views import (
    process_journal_and_generate_report,
    generate_monthly_report
)

from accounts.normalize_journals import build_compiled_month
from accounts.behaviour_engine import run_behavior_engine
from accounts.memory_engine import run_memory_engine
from accounts.security import safe_decrypt, encrypt_text
from django.core.cache import cache


class Command(BaseCommand):
    help = "Catch up missed reports (FULL INTELLIGENCE PIPELINE)"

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
                self.stdout.write("⚠️ No journals → skipping")
                continue

            start_date = first_journal.created_at.date()
            current_date = start_date

            while current_date <= yesterday:

                self.stdout.write(f"➡️ Checking {current_date}")

                # ==================================================
                # 🟢 DAILY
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
                            with journal.content_file.open("rb") as f:
                                raw = f.read()
                                journal_text = safe_decrypt(raw)

                            if not journal_text or not journal_text.strip():
                                try:
                                    journal_text = raw.decode("utf-8", errors="ignore")
                                except:
                                    journal_text = ""

                            if isinstance(journal_text, bytes):
                                journal_text = journal_text.decode("utf-8")

                            original_now = timezone.now
                            timezone.now = lambda: timezone.make_aware(
                                datetime.combine(current_date, datetime.min.time())
                            )

                            process_journal_and_generate_report(user, journal_text)
                            cache.delete(f"daily_reports_{user.user.id}")
                            cache.delete(f"today_journal_{user.user.id}")

                            timezone.now = original_now

                            self.stdout.write("✅ Daily backfilled")

                        except Exception as e:
                            self.stdout.write(f"❌ Daily error: {e}")
                    else:
                        self.stdout.write("⚠️ No journal")

                else:
                    self.stdout.write("⏭️ Daily exists")

                # ==================================================
                # 🔴 MONTHLY
                # ==================================================
                next_day = current_date + timedelta(days=1)

                if next_day.month != current_date.month:

                    year = current_date.strftime("%Y")
                    month_id = current_date.strftime("%Y-%m")
                    month_start = current_date.replace(day=1)

                    monthly_exists = Report.objects.filter(
                        user=user,
                        report_type="monthly",
                        reference_date=month_start
                    ).exists()

                    if not monthly_exists:

                        self.stdout.write(f"\n📊 Generating monthly → {month_id}")

                        try:
                            # -----------------------------------------
                            # STEP 1: NORMALIZATION
                            # -----------------------------------------
                            self.stdout.write("🧠 Normalization...")
                            compiled_path = build_compiled_month(user_id, month_id)

                            if not compiled_path:
                                self.stdout.write("⚠️ No processed data")
                                current_date += timedelta(days=1)
                                continue

                            # -----------------------------------------
                            # STEP 2: BEHAVIOR ENGINE
                            # -----------------------------------------
                            self.stdout.write("🧠 Behavior analysis...")
                            insight_path = run_behavior_engine(user_id, month_id)

                            if not insight_path:
                                self.stdout.write("⚠️ Behavior failed")
                                current_date += timedelta(days=1)
                                continue

                            # -----------------------------------------
                            # STEP 3: MEMORY ENGINE
                            # -----------------------------------------
                            self.stdout.write("🧠 Memory update...")
                            memory_path = run_memory_engine(user_id, month_id)

                            # -----------------------------------------
                            # S3 PATHS
                            # -----------------------------------------
                            base_path = f"reports/{user_id}/{year}/{month_id}"
                            processed_file = f"{base_path}/processed/{month_id}.json"

                            if not default_storage.exists(processed_file):
                                self.stdout.write("⚠️ No processed file")
                                current_date += timedelta(days=1)
                                continue

                            with default_storage.open(processed_file, "r") as f:
                                processed_data = json.load(f)

                            with default_storage.open(insight_path, "r") as f:
                                insight_data = json.load(f)

                            memory_data = {}
                            if memory_path and default_storage.exists(memory_path):
                                with default_storage.open(memory_path, "r") as f:
                                    memory_data = json.load(f)

                            entry_count = len(processed_data.get("entries", []))

                            if entry_count == 0:
                                self.stdout.write("⚠️ No entries")
                                current_date += timedelta(days=1)
                                continue

                            self.stdout.write(f"📊 Entries: {entry_count}")

                            # -----------------------------------------
                            # GOALSHEET (S3 SAFE)
                            # -----------------------------------------
                            goalsheet_text = ""
                            if user.goalsheet_file:
                                try:
                                    with user.goalsheet_file.open("rb") as f:
                                        raw = f.read()
                                        goalsheet_text = raw.decode("utf-8", errors="ignore")
                                except:
                                    goalsheet_text = ""

                            # -----------------------------------------
                            # FINAL REPORT
                            # -----------------------------------------
                            monthly_text = generate_monthly_report(
                                insight_data,
                                processed_data,
                                goalsheet_text,
                                user.personal_info or {},
                                memory_data,
                                entry_count=entry_count
                            )

                            # -----------------------------------------
                            # SAVE (S3)
                            # -----------------------------------------
                            monthly_file_path = f"{base_path}/monthly/{month_id}.txt"

                            encrypted = encrypt_text(monthly_text)

                            default_storage.save(
                                monthly_file_path,
                                ContentFile(encrypted)
                            )

                            Report.objects.create(
                                user=user,
                                report_type="monthly",
                                reference_date=month_start,
                                file_path=monthly_file_path,
                                status="final"
                            )
                            cache.delete(f"monthly_reports_{user.user.id}")

                            self.stdout.write("✅ Monthly generated")

                        except Exception as e:
                            self.stdout.write(f"❌ Monthly error: {e}")

                    else:
                        self.stdout.write("⏭️ Monthly exists")

                current_date += timedelta(days=1)

        self.stdout.write("\n🎉 Catch-up complete\n")