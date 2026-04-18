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

from accounts.normalize_journals import build_compiled_month
from accounts.behaviour_engine import run_behavior_engine
from accounts.memory_engine import run_memory_engine
from accounts.security import safe_decrypt, encrypt_text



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

                            # 🔥 fallback safety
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
                            # LOAD FILES
                            # -----------------------------------------
                            base_path = os.path.join(
                                "media/reports",
                                str(user_id),
                                year,
                                month_id
                            )

                            processed_file = os.path.join(base_path, "processed", f"{month_id}.json")

                            if not os.path.exists(processed_file):
                                self.stdout.write("⚠️ No processed file")
                                current_date += timedelta(days=1)
                                continue

                            with open(processed_file, "r") as f:
                                processed_data = json.load(f)

                            with open(insight_path, "r") as f:
                                insight_data = json.load(f)

                            memory_data = {}
                            if memory_path and os.path.exists(memory_path):
                                with open(memory_path, "r") as f:
                                    memory_data = json.load(f)

                            entry_count = len(processed_data.get("entries", []))

                            if entry_count == 0:
                                self.stdout.write("⚠️ No entries")
                                current_date += timedelta(days=1)
                                continue

                            self.stdout.write(f"📊 Entries: {entry_count}")

                            # -----------------------------------------
                            # FINAL REPORT
                            # -----------------------------------------
                            monthly_text = generate_monthly_report(
                                insight_data,
                                processed_data,
                                user.goalsheet_file.path if user.goalsheet_file else "",
                                user.personal_info or {},
                                memory_data,
                                entry_count=entry_count
                            )

                            # -----------------------------------------
                            # SAVE
                            # -----------------------------------------
                            monthly_dir = os.path.join(base_path, "monthly")
                            os.makedirs(monthly_dir, exist_ok=True)

                            monthly_file_path = os.path.join(monthly_dir, f"{month_id}.txt")

                            encrypted = encrypt_text(monthly_text)

                            with open(monthly_file_path, "wb") as f:
                                f.write(encrypted)

                            Report.objects.create(
                                user=user,
                                report_type="monthly",
                                reference_date=month_start,
                                file_path=monthly_file_path,
                                status="final"
                            )

                            self.stdout.write("✅ Monthly generated")

                        except Exception as e:
                            self.stdout.write(f"❌ Monthly error: {e}")

                    else:
                        self.stdout.write("⏭️ Monthly exists")

                current_date += timedelta(days=1)

        self.stdout.write("\n🎉 Catch-up complete\n")