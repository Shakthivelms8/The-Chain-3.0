import os
import io
import shutil

from django.db import transaction
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet

from .models import Blog, Report
from accounts.security import safe_decrypt   # 🔥 IMPORTANT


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
    # 📓 JOURNALS (DECRYPTED)
    # ----------------------------
    content.append(Paragraph("Journals", styles["Heading2"]))
    content.append(Spacer(1, 10))

    for blog in data["blogs"]:
        try:
            if blog.content_file and os.path.exists(blog.content_file.path):

                with blog.content_file.open("rb") as f:
                    raw = f.read()
                    text = safe_decrypt(raw)

                # 🔥 fallback safety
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
    # 📊 REPORTS (READY FOR FUTURE ENCRYPTION)
    # ----------------------------
    content.append(Paragraph("Reports", styles["Heading2"]))
    content.append(Spacer(1, 10))

    for report in data["reports"]:
        try:
            if os.path.exists(report.file_path):

                with open(report.file_path, "rb") as f:
                    raw = f.read()
                    text = safe_decrypt(raw)

                # 🔥 fallback (old reports not encrypted)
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

    # ----------------------------
    # 🧾 BUILD PDF
    # ----------------------------
    doc.build(content)
    buffer.seek(0)

    pdf = buffer.read()
    buffer.close()

    return pdf


# -----------------------------------
# 🗑️ 3. DELETE USER DATA (ZERO TRACE)
# -----------------------------------
def delete_user_data(data):
    user = data["user"]
    profile = data["profile"]

    with transaction.atomic():

        # ----------------------------
        # 🗑️ BLOGS + JOURNAL FILES + IMAGES
        # ----------------------------
        for blog in data["blogs"]:
            try:
                if blog.content_file:
                    path = blog.content_file.path
                    if os.path.exists(path):
                        os.remove(path)

                for img in blog.images.all():
                    if img.image:
                        img_path = img.image.path
                        if os.path.exists(img_path):
                            os.remove(img_path)

            except Exception as e:
                print("Blog delete error:", e)

        # ----------------------------
        # 🗑️ REPORT FILES
        # ----------------------------
        for report in data["reports"]:
            try:
                if os.path.exists(report.file_path):
                    os.remove(report.file_path)
            except Exception as e:
                print("Report delete error:", e)

        # ----------------------------
        # 🗑️ LIBRARY FILE
        # ----------------------------
        if data["library"]:
            try:
                if data["library"].library_file:
                    lib_path = data["library"].library_file.path
                    if os.path.exists(lib_path):
                        os.remove(lib_path)
                data["library"].delete()
            except Exception as e:
                print("Library delete error:", e)

        # ----------------------------
        # 🗑️ PROFILE FILES
        # ----------------------------
        try:
            if profile.profile_picture:
                pic_path = profile.profile_picture.path
                if os.path.exists(pic_path):
                    os.remove(pic_path)
        except Exception as e:
            print("Profile pic delete error:", e)

        try:
            if profile.goalsheet_file:
                goal_path = profile.goalsheet_file.path
                if os.path.exists(goal_path):
                    os.remove(goal_path)
        except Exception as e:
            print("Goalsheet delete error:", e)

        # ----------------------------
        # 🧹 DELETE REPORT FOLDER
        # ----------------------------
        try:
            report_folder = os.path.join("media/reports", str(user.id))
            if os.path.exists(report_folder):
                shutil.rmtree(report_folder)
        except Exception as e:
            print("Report folder delete error:", e)

        # ----------------------------
        # 🧨 FINAL DELETE
        # ----------------------------
        user.delete()