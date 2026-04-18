from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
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
    help = "Generate daily and monthly reports (FULL INTELLIGENCE PIPELINE)"

    def handle(self, *args, **kwargs):

        now = timezone.localtime()
        today = now.date()

        self.stdout.write(f"\n🚀 Report Job for {today}\n")

        users = UserProfile.objects.all()

        for user in users:

            user_id = user.user.id
            self.stdout.write(f"\n👤 Processing → {user.user.username}")

            # ==================================================
            # 🟢 DAILY REPORT (REAL-TIME)
            # ==================================================
            journal = Blog.objects.filter(
                user=user,
                created_at__date=today
            ).order_by("-created_at").first()

            if journal:
                try:
                    with journal.content_file.open("rb") as f:
                        raw = f.read()
                        journal_text = safe_decrypt(raw)

                    # 🔥 fallback
                    if not journal_text or not journal_text.strip():
                        try:
                            journal_text = raw.decode("utf-8", errors="ignore")
                        except:
                            journal_text = ""

                    if isinstance(journal_text, bytes):
                        journal_text = journal_text.decode("utf-8")

                    process_journal_and_generate_report(user, journal_text)
                    self.stdout.write("✅ Daily report generated")

                except Exception as e:
                    self.stdout.write(f"❌ Daily error: {e}")
            else:
                self.stdout.write("⚠️ No journal today")

            # ==================================================
            # 🔴 MONTHLY REPORT (NEW PIPELINE)
            # ==================================================
            next_day = today + timedelta(days=1)

            if next_day.month != today.month:  # last day of month

                year = today.strftime("%Y")
                month_id = today.strftime("%Y-%m")
                month_start = today.replace(day=1)

                exists = Report.objects.filter(
                    user=user,
                    report_type="monthly",
                    reference_date=month_start
                ).exists()

                if exists:
                    self.stdout.write("⏭️ Monthly already exists")
                    continue

                self.stdout.write(f"📊 Generating monthly → {month_id}")

                try:
                    # =========================================
                    # 🧠 STEP 1: NORMALIZATION
                    # =========================================
                    self.stdout.write("🧠 Normalization...")
                    compiled_path = build_compiled_month(user_id, month_id)

                    if not compiled_path:
                        self.stdout.write("⚠️ No processed data → skipping monthly")
                        continue

                    # =========================================
                    # 🧠 STEP 2: BEHAVIOR ENGINE
                    # =========================================
                    self.stdout.write("🧠 Behavior analysis...")
                    insight_path = run_behavior_engine(user_id, month_id)

                    if not insight_path:
                        self.stdout.write("⚠️ Behavior failed")
                        continue

                    # =========================================
                    # 🧠 STEP 3: MEMORY ENGINE
                    # =========================================
                    self.stdout.write("🧠 Memory update...")
                    memory_path = run_memory_engine(user_id, month_id)

                    # =========================================
                    # 📁 LOAD FILES
                    # =========================================
                    base_path = os.path.join(
                        "media/reports",
                        str(user_id),
                        year,
                        month_id
                    )

                    processed_file = os.path.join(
                        base_path,
                        "processed",
                        f"{month_id}.json"
                    )

                    if not os.path.exists(processed_file):
                        self.stdout.write("⚠️ No processed file → skipping monthly")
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
                        self.stdout.write("⚠️ No entries → skipping monthly")
                        continue

                    self.stdout.write(f"📊 Entries: {entry_count}")

                    # =========================================
                    # 🧠 FINAL REPORT
                    # =========================================
                    monthly_text = generate_monthly_report(
                        insight_data,
                        processed_data,
                        user.goalsheet_file.path if user.goalsheet_file else "",
                        user.personal_info or {},
                        memory_data,
                        entry_count=entry_count
                    )

                    # =========================================
                    # 💾 SAVE REPORT
                    # =========================================
                    monthly_dir = os.path.join(base_path, "monthly")
                    os.makedirs(monthly_dir, exist_ok=True)

                    monthly_file_path = os.path.join(
                        monthly_dir,
                        f"{month_id}.txt"
                    )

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