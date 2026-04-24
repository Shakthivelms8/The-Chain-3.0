from django.db import transaction
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

import io
import json

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet

from .models import Blog, Report
from accounts.security import safe_decrypt


# -----------------------------------
# 📦 1. COLLECT USER DATA
# -----------------------------------
def collect_user_data(user):
    profile = user.profile

    data = {
        "user": user,
        "profile": profile,
        "blogs": list(profile.blogs.all()),
        "reports": list(profile.reports.all()),
        "library": getattr(profile, "library", None),
        "personal_info": profile.personal_info or {},
        "goalsheet": profile.goalsheet_file
    }

    return data


# -----------------------------------
# 📄 2. GENERATE STRUCTURED PDF
# -----------------------------------
def generate_user_pdf(data):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()
    content = []

    user = data["user"]
    profile = data["profile"]

    # ----------------------------
    # 👤 USER INFO
    # ----------------------------
    content.append(Paragraph("User Information", styles["Title"]))
    content.append(Spacer(1, 10))
    content.append(Paragraph(f"Username: {user.username}", styles["Normal"]))
    content.append(Paragraph(f"Email: {user.email}", styles["Normal"]))
    content.append(Paragraph(f"Full Name: {profile.full_name}", styles["Normal"]))
    content.append(Spacer(1, 20))
    content.append(PageBreak())

    # ----------------------------
    # 🧾 PERSONAL INFO
    # ----------------------------
    if data["personal_info"]:
        content.append(Paragraph("Personal Info", styles["Heading2"]))
        content.append(Spacer(1, 10))

        for key, value in data["personal_info"].items():
            content.append(Paragraph(f"{key}: {value}", styles["Normal"]))

        content.append(PageBreak())

    # ----------------------------
    # 🎯 GOALSHEET
    # ----------------------------
    if data["goalsheet"]:
        content.append(Paragraph("Goalsheet", styles["Heading2"]))
        content.append(Spacer(1, 10))

        try:
            with data["goalsheet"].open("rb") as f:
                raw = f.read()

            text = raw.decode("utf-8", errors="ignore")

            for line in text.split("\n"):
                content.append(Paragraph(line, styles["Normal"]))

        except Exception as e:
            print("Goalsheet read error:", e)
            content.append(Paragraph("Error reading goalsheet", styles["Normal"]))

        content.append(PageBreak())

    # ----------------------------
    # 📓 JOURNALS (S3 SAFE)
    # ----------------------------
    content.append(Paragraph("Journals", styles["Heading2"]))
    content.append(Spacer(1, 10))

    for blog in data["blogs"]:
        try:
            if blog.content_file:
                with blog.content_file.open("rb") as f:
                    raw = f.read()
                    text = safe_decrypt(raw)

                if not text or not text.strip():
                    text = raw.decode("utf-8", errors="ignore")

                content.append(Paragraph(str(blog.created_at), styles["Heading3"]))
                content.append(Spacer(1, 8))

                for line in text.split("\n"):
                    content.append(Paragraph(line, styles["Normal"]))

                content.append(Spacer(1, 20))

        except Exception as e:
            print("Blog read error:", e)
            continue

    content.append(PageBreak())

    # ----------------------------
    # 📊 REPORTS (S3 SAFE)
    # ----------------------------
    content.append(Paragraph("Reports", styles["Heading2"]))
    content.append(Spacer(1, 10))

    for report in data["reports"]:
        try:
            file_path = report.file_path

            if file_path.startswith("media/"):
                file_path = file_path[6:]

            if default_storage.exists(file_path):
                with default_storage.open(file_path, "rb") as f:
                    raw = f.read()
                    text = safe_decrypt(raw)

                if not text or not text.strip():
                    text = raw.decode("utf-8", errors="ignore")

                content.append(Paragraph(str(report.reference_date), styles["Heading3"]))
                content.append(Spacer(1, 8))

                for line in text.split("\n"):
                    content.append(Paragraph(line, styles["Normal"]))

                content.append(Spacer(1, 20))

        except Exception as e:
            print("Report read error:", e)
            continue

    doc.build(content)
    buffer.seek(0)

    pdf = buffer.read()
    buffer.close()

    return pdf


# -----------------------------------
# 🗑️ 3. DELETE USER DATA (S3 SAFE)
# -----------------------------------
def delete_user_data(data):
    user = data["user"]
    profile = data["profile"]

    with transaction.atomic():

        # ----------------------------
        # 🗑️ BLOGS + FILES
        # ----------------------------
        for blog in data["blogs"]:
            try:
                if blog.content_file:
                    blog.content_file.delete(save=False)

                for img in blog.images.all():
                    if img.image:
                        img.image.delete(save=False)

            except Exception as e:
                print("Blog delete error:", e)

        # ----------------------------
        # 🗑️ REPORT FILES
        # ----------------------------
        for report in data["reports"]:
            try:
                file_path = report.file_path

                if file_path.startswith("media/"):
                    file_path = file_path[6:]

                if default_storage.exists(file_path):
                    default_storage.delete(file_path)

            except Exception as e:
                print("Report delete error:", e)

        # ----------------------------
        # 🗑️ LIBRARY FILE
        # ----------------------------
        if data["library"]:
            try:
                if data["library"].library_file:
                    data["library"].library_file.delete(save=False)
                data["library"].delete()
            except Exception as e:
                print("Library delete error:", e)

        # ----------------------------
        # 🗑️ PROFILE FILES
        # ----------------------------
        try:
            if profile.profile_picture:
                profile.profile_picture.delete(save=False)
        except Exception as e:
            print("Profile pic delete error:", e)

        try:
            if profile.goalsheet_file:
                profile.goalsheet_file.delete(save=False)
        except Exception as e:
            print("Goalsheet delete error:", e)

        # ----------------------------
        # 🧨 FINAL DELETE
        # ----------------------------
        user.delete()