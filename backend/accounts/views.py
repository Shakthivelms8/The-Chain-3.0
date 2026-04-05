from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.http import HttpResponse
from django.http import FileResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings
from django.core.files.base import ContentFile
from django.views.decorators.http import require_POST

from .models import CustomUser, UserProfile, Blog, Library, JournalImage, Report
from .llm_processor import (
    process_goalsheet_text,
    rephrase_text_with_ollama,
    analyze_goalsheet_for_books,
    generate_books_from_goalsheet,
    generate_book_takeaways,
    analyze_journal_entry,
    generate_daily_report,
    update_weekly_json,
    generate_weekly_report,
    update_monthly_json, 
    generate_monthly_report

)

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from urllib.parse import urlparse
from datetime import date
import os
import io
import json
import re
import logging
import requests
from django.utils import timezone
from datetime import datetime, timedelta
from accounts.profiletracker import track_profile_change
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from io import BytesIO

def home_view(request):
    return render(request, 'accounts/home.html')

# Render register page
def register_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    return render(request, 'accounts/register.html')

# Render signin page
def signin_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    return render(request, 'accounts/signin.html')

def community_view(request):
    return render(request, 'accounts/community.html')

def fgp_view(request):
    return render(request, 'accounts/fgp.html')

@login_required
def goalsheet_view(request):
    return render(request, 'accounts/goalsheet.html')

@login_required
def library_view(request):
    return render(request, 'accounts/library.html')


@login_required
def reports_view(request):
    return render(request, 'accounts/reports.html')


# Test API
def test_api(request):
    return JsonResponse({"message": "Test response working!"})

# Check Email
def check_email(request):
    email = request.GET.get('email')
    if not email:
        return JsonResponse({"error": "Email is required"}, status=400)

    exists = CustomUser.objects.filter(email=email).exists()

    return JsonResponse({
        "exists": exists,
    })


# Check Username
def check_username(request):
    username = request.GET.get('username')
    if not username:
        return JsonResponse({"error": "Username is required"}, status=400)

    exists = CustomUser.objects.filter(username=username).exists()
    return JsonResponse({"exists": exists})

# Register User
@csrf_exempt
def register_user(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    data = json.loads(request.body)
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    full_name = data.get("fullName")
    phone_number = data.get("phoneNumber")

    if not all([username, email, password, full_name]):
        return JsonResponse({"error": "Missing required fields"}, status=400)

    # Check if user exists
    if CustomUser.objects.filter(username=username).exists() or CustomUser.objects.filter(email=email).exists():
        return JsonResponse({"error": "User already exists"}, status=400)

    hashed_password = make_password(password)

    # Create user
    user = CustomUser.objects.create(username=username, email=email, password=hashed_password)
    # Create profile
    UserProfile.objects.get_or_create(
        user=user,
        defaults={
            "user_type": "credentials",
            "full_name": full_name,
            "phone_number": phone_number,
        }
    )

    return JsonResponse({"message": "User registered successfully"}, status=201)

# Verify Password
@csrf_exempt
def verify_password(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    data = json.loads(request.body)
    user_input = data.get("user")
    password = data.get("password")

    try:
        user = CustomUser.objects.get(username=user_input)
    except CustomUser.DoesNotExist:
        try:
            user = CustomUser.objects.get(email=user_input)
        except CustomUser.DoesNotExist:
            return JsonResponse({"valid": False, "message": "Invalid username/email"})

    if check_password(password, user.password):
        # Proper Django login
        login(request, user)  # ✅ attaches user to the session for @login_required
        return JsonResponse({"valid": True, "message": "Login successful"})
    else:
        return JsonResponse({"valid": False, "message": "Invalid password"})

# Get User Profile
@login_required(login_url='/signin/')
def get_user_profile(request, email):
    try:
        user = CustomUser.objects.get(email=email)
                # 🔒 Prevent accessing other users' data
        if user != request.user:
            return JsonResponse({"status": "error", "message": "Unauthorized"}, status=403)

        profile = UserProfile.objects.get(user=user)

        response = {
            "email": user.email,
            "username": user.username,
            "fullName": profile.full_name,
            "userType": profile.user_type
        }

        return JsonResponse({"status": "success", "user": response})

    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=404)

# Get User Info (ID) by username or email
@login_required
def user_info(request):
    user = request.user
    try:
        profile = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        profile = None

    return JsonResponse({
        "username": user.username,
        "email": user.email,
        "fullName": profile.full_name if profile else '',
        "phoneNumber": profile.phone_number if profile else '',
        "profile_picture": profile.profile_picture.url if profile and profile.profile_picture else '',
    })



@csrf_exempt
def google_signin(request):
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        credential = data.get("credential")

        if not credential:
            return JsonResponse({"status": "error", "message": "Missing credential"}, status=400)

        # ✅ VERIFY TOKEN WITH GOOGLE
        idinfo = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID
        )

        email = idinfo.get("email")
        full_name = idinfo.get("name")

        if not email:
            return JsonResponse({"status": "error", "message": "Email not available"}, status=400)

        # ✅ CREATE OR GET USER
        user, created = CustomUser.objects.get_or_create(
            email=email,
            defaults={
                "username": email.split("@")[0],
                "first_name": full_name or ""
            }
        )

        # ✅ CREATE PROFILE IF NEW
        profile, profile_created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "user_type": "google",
                "full_name": full_name or "",
            }
        )

        # ✅ LOGIN USER (IMPORTANT)
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')

        return JsonResponse({
            "status": "success",
            "redirect": "/dashboard/"  # change if needed
        })

    except ValueError:
        return JsonResponse({"status": "error", "message": "Invalid Google token"}, status=400)

    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

# Check if email exists for password reset
def check_user_for_reset(request):
    email = request.GET.get("email")
    if not email:
        return JsonResponse({"status": "error", "message": "Email is required"}, status=400)

    # Check if user exists in CustomUser
    if CustomUser.objects.filter(email=email).exists():
        return JsonResponse({"status": "exists"})
    else:
        return JsonResponse({"status": "not_found"})

@csrf_exempt
def reset_password(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST method required"}, status=405)

    try:
        data = json.loads(request.body)
        email = data.get("email")
        new_password = data.get("new_password")

        if not email or not new_password:
            return JsonResponse({"success": False, "message": "Email and new password are required"}, status=400)

        # Try finding the user in CustomUser
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return JsonResponse({"success": False, "message": "User not found"}, status=404)

        # Check if new password is same as old password
        if check_password(new_password, user.password):
            return JsonResponse({"success": False, "message": "New password cannot be the same as the old password"}, status=400)

        # Update password
        user.password = make_password(new_password)
        user.save()

        return JsonResponse({"success": True, "message": "Password reset successful!"})

    except Exception as e:
        return JsonResponse({"success": False, "message": f"An error occurred: {str(e)}"}, status=500)

@login_required(login_url='/signin/')
def dashboard(request):
    user = request.user  # Django injects the logged-in user

    try:
        profile = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        profile = None

    context = {
        "username": user.username,
        "full_name": profile.full_name if profile else '',
        "email": user.email,
        "phone_number": profile.phone_number if profile else '',
        "profile_picture": profile.profile_picture.url if profile and profile.profile_picture else '',
    }
    return render(request, 'accounts/dashboard.html', context)

@login_required(login_url='/signin/')
def settings_view(request):
    user = request.user
    try:
        profile = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        profile = None

    context = {
        "username": user.username,
        "full_name": profile.full_name if profile else '',
        "email": user.email,
        "phone_number": profile.phone_number if profile else '',
        "profile_picture": profile.profile_picture.url if profile and profile.profile_picture else '',
    }
    return render(request, 'accounts/settings.html', context)




def logout_view(request):
    logout(request)  # Clear session and auth info
    return redirect('/signin/')  # Redirect to sign-in page

@login_required(login_url='/signin/')
@csrf_exempt  # Needed if using JS fetch without csrftoken header
def upload_profile_picture(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    user = request.user
    profile = None
    try:
        profile = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)

    file = request.FILES.get('profile_picture')
    if not file:
        return JsonResponse({"error": "No file uploaded"}, status=400)

    allowed_types = [
        'image/jpeg',
        'image/jpg',
        'image/png',
        'image/heic',
        'image/webp'
    ]

    if file.content_type not in allowed_types:
        return JsonResponse({"error": "Unsupported image format"}, status=400)

    # Save file to MEDIA_ROOT/profile_pictures/<username>.jpg
    upload_path = f'profile_pictures/{user.username}_{file.name}'
    full_path = os.path.join(settings.MEDIA_ROOT, upload_path)

    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'wb+') as f:
        for chunk in file.chunks():
            f.write(chunk)

    # Update profile picture path
    profile.profile_picture = upload_path
    profile.save()

    # Return URL
    image_url = settings.MEDIA_URL + upload_path
    return JsonResponse({"profile_picture": image_url})

@login_required(login_url='/signin/')
@csrf_exempt
def update_profile(request):
    """
    Update user's username and phone number.
    Expects JSON: { "username": "...", "phoneNumber": "..." }
    """
    if request.method != "PUT":
        return JsonResponse({"success": False, "message": "PUT method required"}, status=405)

    try:
        import json
        data = json.loads(request.body)
        username = data.get("username")
        phone_number = data.get("phoneNumber")

        if not username and not phone_number:
            return JsonResponse({"success": False, "message": "No data to update"}, status=400)

        user = request.user
        profile = UserProfile.objects.get(user=user)

        # Update username in user model
        if username and username != user.username:
            if CustomUser.objects.filter(username=username).exclude(id=user.id).exists():
                return JsonResponse({"success": False, "message": "Username already taken"}, status=400)
            user.username = username
            user.save()

        # Update phone number in profile
        if phone_number:
            profile.phone_number = phone_number
            profile.save()

        return JsonResponse({
            "success": True,
            "message": "Profile updated successfully",
            "username": user.username,
            "phoneNumber": profile.phone_number
        })

    except UserProfile.DoesNotExist:
        return JsonResponse({"success": False, "message": "Profile not found"}, status=404)
    except Exception as e:
        return JsonResponse({"success": False, "message": str(e)}, status=500)
    


# Update password for logged-in user
@login_required
@csrf_exempt
def update_logged_in_password(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST method required"}, status=405)

    try:
        data = json.loads(request.body)
        new_password = data.get("new_password")
        if not new_password:
            return JsonResponse({"success": False, "message": "Missing new password"}, status=400)

        user = request.user

        if check_password(new_password, user.password):
            return JsonResponse({"success": False, "message": "Password cannot be the same as the old one"}, status=400)

        user.password = make_password(new_password)
        user.save()

        return JsonResponse({"success": True, "message": "Password updated successfully"}, status=200)

    except Exception as e:
        return JsonResponse({"success": False, "message": f"An error occurred: {str(e)}"}, status=500)
    
@login_required(login_url='/signin/')
def fetch_logged_in_user_profile(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET method required"}, status=405)
    
    user = request.user
    try:
        profile = UserProfile.objects.get(user=user)
        return JsonResponse({
            "email": user.email,
            "username": user.username,
            "phoneNumber": profile.phone_number if profile else '',
            "fullName": profile.full_name if profile else ''
        })
    except UserProfile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
@login_required
@csrf_exempt
def save_journal(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    text = request.POST.get("text", "")
    images = request.FILES.getlist("images")

    if not text.strip() and not images:
        return JsonResponse({"error": "Empty journal"}, status=400)

    user_profile = UserProfile.objects.get(user=request.user)
    today = timezone.localdate()
    is_locked = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=today
    ).exists()

    if is_locked:
        return JsonResponse({"error": "Journal locked"}, status=403)

    # Get or create today's blog
    blog, created = Blog.objects.get_or_create(
        user=user_profile,
        created_at__date=today,
        defaults={
            "title": f"Entry {today.strftime('%Y-%m-%d')}",
        }
    )

    # ---------- SAVE TEXT ----------
    filename = f"journal_{request.user.username}_{today.strftime('%Y%m%d')}.txt"
    file_content = ContentFile(text.encode("utf-8"))

    if blog.content_file:
        blog.content_file.delete(save=False)

    blog.content_file.save(filename, file_content)
    blog.save()

    # ---------- SAVE IMAGES ----------
    for img in images:
        JournalImage.objects.create(
            blog=blog,
            image=img
        )

    return JsonResponse({
        "message": "Journal saved",
        "file": blog.content_file.url
    })

def blogs(request):
    return render(request, "accounts/blog.html")

@login_required
def get_blogs(request):
    user_profile = UserProfile.objects.get(user=request.user)
    blogs = Blog.objects.filter(user=user_profile).order_by("-created_at")

    data = []
    for blog in blogs:
        preview_text = "(Preview unavailable)"

        # 🔥 CHANGE 1: Ensure file exists before trying to read it
        if blog.content_file and blog.content_file.name:
            try:
                # 🔥 CHANGE 2: Check if file physically exists on disk
                if not os.path.exists(blog.content_file.path):
                    continue  # Skip this blog if file is missing

                file_path = blog.content_file.path
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    preview_text = f.read(200).replace("\n", " ")

            except Exception as e:
                print(f"[ERROR] Unable to read file preview for {blog.title}: {e}")
                continue  # Skip corrupted entries safely

        else:
            continue  # 🔥 CHANGE 3: Skip if no file attached at all

        # Get first image (if exists)
        image_urls = [img.image.url for img in blog.images.all()]

        data.append({
            "id": blog.id,
            "title": blog.title,
            "date": blog.created_at.strftime("%Y-%m-%d"),
            "url": blog.content_file.url if blog.content_file else "",
            "preview": preview_text,
            "images": image_urls,   # <-- send list now
        })

    return JsonResponse({"blogs": data})


@login_required
@require_POST
def delete_journal_image(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        image_url = data.get("url")
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not image_url:
        return JsonResponse({"error": "No image url provided"}, status=400)

    try:
        parsed = urlparse(image_url)
        image_path = parsed.path.lstrip("/")  # remove leading slash

        image = JournalImage.objects.filter(
            blog__user__user=request.user,
            image=image_path
        ).first()

        if not image:
            image = JournalImage.objects.filter(
                blog__user__user=request.user,
                image__icontains=os.path.basename(image_path)
            ).first()

        # Delete file from storage
        image.image.delete(save=False)

        # Delete DB record
        image.delete()

        return JsonResponse({"success": True})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
    
    
@login_required
def get_today_journal(request):
    user_profile = UserProfile.objects.get(user=request.user)
    today = timezone.localdate()
    is_locked = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=today
    ).exists()
    today = timezone.localdate()
    blog = Blog.objects.filter(user=user_profile, created_at__date=today).first()

    if blog:
        try:
            with blog.content_file.open("r") as f:
                content = f.read()
        except:
            content = ""

        image_urls = [img.image.url for img in blog.images.all()]

        return JsonResponse({
            "text": content,
            "images": image_urls,
            "is_locked": is_locked
        })

    return JsonResponse({"text": "", "images": []})

    
@login_required(login_url='/signin/')
@csrf_exempt
def rephrase_text(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        data = json.loads(request.body)
        text = data.get("text", "").strip()

        if not text:
            return JsonResponse({"error": "No text provided"}, status=400)

        # ✅ Use Ollama Cloud function
        rephrased_output = rephrase_text_with_ollama(text)

        if not rephrased_output:
            return JsonResponse({"error": "LLM failed to rephrase"}, status=500)

        return JsonResponse({"rephrased": rephrased_output})

    except Exception as e:
        print(f"Error: {e}")
        return JsonResponse({"error": "Internal error"}, status=500)


@login_required
@csrf_exempt
def save_goalsheet(request):
    if request.method == "POST":
        data = json.loads(request.body)
        text = data.get("text", "").strip()
        no_ai = data.get("no_ai", False)  # 🆕 detect no-AI save mode

        if not text:
            return JsonResponse({"error": "Empty goalsheet"}, status=400)

        user_profile = UserProfile.objects.get(user=request.user)

        if no_ai:
            # 🧠 Direct save mode, no LLM processing
            final_text = text
        else:
            # --- Process with LLM (safe wrapper) ---
            try:
                processed_text = process_goalsheet_text(text)
                if not processed_text or "Values:" not in processed_text:
                    processed_text = None
            except Exception as e:
                print(f"⚠️ LLM processing failed: {e}")
                processed_text = None

            final_text = processed_text if processed_text else text

        # --- Save to file ---
        filename = f"goalsheet_{request.user.username}.txt"
        file_content = ContentFile(final_text.encode("utf-8"))

        if user_profile.goalsheet_file:
            user_profile.goalsheet_file.delete(save=False)

        user_profile.goalsheet_file.save(filename, file_content)
        user_profile.save()
        track_profile_change(user_profile, "goalsheet", final_text)

        if no_ai:
            return JsonResponse({
                "message": "✅ Goalsheet saved without AI processing.",
                "text": final_text
            })
        elif processed_text:
            return JsonResponse({
                "message": "✅ Goalsheet processed and saved successfully!",
                "text": processed_text
            })
        else:
            return JsonResponse({
                "message": "⚠️ AI processing failed. Your raw goalsheet was saved safely.",
                "text": text
            })

    return JsonResponse({"error": "Invalid method"}, status=405)



@login_required
def get_goalsheet(request):
    user_profile = UserProfile.objects.get(user=request.user)

    if user_profile.goalsheet_file:
        try:
            # ✅ Read safely with UTF-8 and ignore invalid characters
            with user_profile.goalsheet_file.open("rb") as f:
                content = io.TextIOWrapper(f, encoding="utf-8", errors="ignore").read()
            return JsonResponse({"text": content})

        except Exception as e:
            print(f"⚠️ Error reading goalsheet: {e}")
            return JsonResponse({"text": "(Error reading goalsheet file.)"})
    else:
        return JsonResponse({"text": None})


@login_required
def generate_library(request):
    try:
        user_profile = UserProfile.objects.get(user=request.user)
        library, created = Library.objects.get_or_create(user=user_profile)

        if library.books_json and not created:
            return JsonResponse({
                "books": library.books_json,
                "from_cache": True
            })

        # Read user's goalsheet
        goalsheet_text = None
        if user_profile.goalsheet_file:
            try:
                with user_profile.goalsheet_file.open("rb") as f:
                    goalsheet_text = io.TextIOWrapper(f, encoding="utf-8", errors="ignore").read()
            except Exception as e:
                print(f"⚠️ Error reading goalsheet: {e}")

        if not goalsheet_text:
            return JsonResponse({"error": "No goalsheet found for this user."}, status=400)

        # Generate books via LLM
        books = generate_books_from_goalsheet(goalsheet_text)
        if not books:
            return JsonResponse({"error": "No valid book titles found or AI failed."}, status=500)

        library.books_json = books

        formatted_text = "📚 Personalized Library\n\n"
        for i, book in enumerate(books, start=1):
            formatted_text += f"{i}. {book['title']}\n"

        filename = f"library_{request.user.username}.txt"
        file_content = ContentFile(formatted_text.encode("utf-8"))

        if library.library_file:
            library.library_file.delete(save=False)

        library.library_file.save(filename, file_content)
        library.save()

        return JsonResponse({
            "books": books,
            "from_cache": False
        })

    except Exception as e:
        print(f"❌ Library generation failed: {e}")
        return JsonResponse({"error": str(e)}, status=500)



@login_required
def refresh_library(request):
    """
    Forces regeneration of a user's library — bypasses cache.
    """
    user_profile = UserProfile.objects.get(user=request.user)
    library, _ = Library.objects.get_or_create(user=user_profile)

    # Remove cached data
    if library.books_json:
        library.books_json = None
    if library.library_file:
        library.library_file.delete(save=False)
    library.save()

    # Force a fresh generation
    return generate_library(request)


@login_required
@csrf_exempt
def get_book_takeaways(request):
    """
    Returns 10 key takeaways for a given book title using the LLM.
    Caches results per book per user for the current day.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    data = json.loads(request.body)
    title = data.get("title", "").strip()

    if not title:
        return JsonResponse({"error": "Book title missing."}, status=400)

    user_profile = UserProfile.objects.get(user=request.user)
    safe_title = re.sub(r'[^a-zA-Z0-9_-]', '_', title)
    cache_key = f"{request.user.username}_{safe_title}_{date.today()}"

    # Use Django cache or your own cache dict if desired
    from django.core.cache import cache
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse({"takeaways": cached, "from_cache": True})

    # Get new AI takeaways
    takeaways = generate_book_takeaways(title)
    if not takeaways:
        return JsonResponse({"error": "Failed to generate takeaways."}, status=500)

    # Cache for 24 hours
    cache.set(cache_key, takeaways, timeout=86400)

    return JsonResponse({"takeaways": takeaways, "from_cache": False})



@login_required
def get_daily_reports(request):
    user_profile = request.user.profile

    reports = Report.objects.filter(
        user=user_profile,
        report_type="daily"
    ).order_by("-reference_date")

    data = []

    for report in reports:

        # 🔥 FIX: absolute path inside Docker
# 🔥 CORRECT PATH
        full_path = os.path.join(settings.MEDIA_ROOT, report.file_path.replace("media/", ""))

        print("📂 Checking daily:", full_path)

        if not os.path.exists(full_path):
            print("❌ Missing daily file:", full_path)
            continue

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            print("❌ Error reading file:", e)
            continue

        data.append({
            "title": str(report.reference_date),
            "preview": content[:200] + "...",
            "full_text": content,
            "status": report.status or "final"
        })

    print("📊 Daily API returning:", len(data))

    return JsonResponse(data, safe=False)


@login_required
def get_weekly_reports(request):
    user_profile = request.user.profile

    reports = Report.objects.filter(
        user=user_profile,
        report_type="weekly"
    ).order_by("-reference_date")

    data = []

    for report in reports:

        full_path = os.path.join(settings.MEDIA_ROOT, report.file_path.replace("media/", ""))

        print("📂 WEEKLY PATH:", full_path)

        if not os.path.exists(full_path):
            print("❌ Missing weekly file:", full_path)
            continue

        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        data.append({
            "title": f"Week of {report.reference_date}",
            "preview": content[:250] + "...",
            "full_text": content,
            "status": report.status
        })

    print("📊 WEEKLY COUNT:", len(data))

    return JsonResponse(data, safe=False)




@login_required
def get_monthly_reports(request):
    user_profile = request.user.profile

    reports = Report.objects.filter(
        user=user_profile,
        report_type="monthly"
    ).order_by("-reference_date")

    response_data = []

    for report in reports:
        try:
            with open(report.file_path, "r", encoding="utf-8") as f:
                full_text = f.read()
        except:
            full_text = "Error loading report."

        response_data.append({
            "title": f"Month of {report.reference_date.strftime('%B %Y')}",
            "preview": full_text[:150] + "...",
            "full_text": full_text,
            "status": report.status
        })

    return JsonResponse(response_data, safe=False)


@csrf_exempt
@require_POST
@login_required
def generate_report_now(request):
    print("🔥 GENERATE VIEW HIT")

    user_profile = request.user.profile
    today = timezone.localdate()

    blog = Blog.objects.filter(
        user=user_profile,
        created_at__date=today
    ).order_by("-created_at").first()

    if not blog:
        return JsonResponse({"error": "No journal found"}, status=400)

    journal_text = ""

    # ✅ Try reading text file safely
    if blog.content_file:
        try:
            with blog.content_file.open("r") as f:
                journal_text = f.read().strip()
        except Exception as e:
            print("⚠ Error reading journal file:", e)

    # 🔍 Check image presence
    has_images = blog.images.exists()

    # ❌ Case: no text + no images
    if not journal_text and not has_images:
        return JsonResponse(
            {"error": "Journal is empty (no text or images)"},
            status=400
        )

    # 🧠 Case: images only → generate placeholder context
    if not journal_text and has_images:
        journal_text = "User uploaded images but did not write any text. Reflect on possible emotional or behavioral intent behind this."

    # 🧠 Case: text + images → enrich context
    elif journal_text and has_images:
        journal_text += "\n\n(Note: The user also attached images to this journal entry.)"

    # 🔥 Generate report
    report_text = process_journal_and_generate_report(
        user_profile,
        journal_text,
    )

    if not report_text:
        return JsonResponse(
            {"error": "Report generation failed"},
            status=500
        )

    return JsonResponse({
        "message": "Draft report generated",
        "preview": report_text[:200] + "..."
    })



def get_previous_week_id(current_week_id):
    from datetime import datetime, timedelta

    year, week = current_week_id.split("-W")
    year = int(year)
    week = int(week)

    first_day = datetime.strptime(f"{year}-W{week}-1", "%Y-W%W-%w")
    previous_week_date = first_day - timedelta(days=7)

    return previous_week_date.strftime("%Y-W%W")


def process_journal_and_generate_report(user_profile, journal_text):
    print("🔥 PIPELINE STARTED")

    from datetime import timedelta
    from django.utils import timezone
    import os

    user_id = user_profile.user.id

    # ✅ CORRECT TIME HANDLING
    now = timezone.localtime()
    today_date = now.date()
    today_str = today_date.strftime("%Y-%m-%d")

    # 🔥 WEEK ID + WEEK START
    week_id = now.strftime("%Y-W%W")
    week_start = today_date - timedelta(days=today_date.weekday())

    # =========================================
    # 🧠 LLM PROCESSING
    # =========================================
    try:
        analysis = analyze_journal_entry(journal_text)
        report_text = generate_daily_report(journal_text, analysis)
    except Exception as e:
        print("❌ LLM failed:", e)
        return None

    # =========================================
    # 📁 SAVE DAILY REPORT
    # =========================================
# =========================================
# 📁 MONTH-BASED STORAGE (NEW)
# =========================================
    month_id = today_date.strftime("%Y-%m")

    daily_dir = os.path.join(
        "media/reports",
        str(user_id),
        month_id,
        "daily"
    )

    os.makedirs(daily_dir, exist_ok=True)

    daily_file_path = os.path.join(daily_dir, f"{today_str}.txt")

    with open(daily_file_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    # =========================================
    # 🧠 SAFE FIELD LENGTH
    # =========================================
    emotion = (analysis.get("emotion") or "")[:100]
    energy = (analysis.get("energy_level") or "")[:50]

    # =========================================
    # 🗃️ SAVE DAILY TO DB
    # =========================================
    Report.objects.update_or_create(
        user=user_profile,
        report_type="daily",
        reference_date=today_date,
        defaults={
            "file_path": daily_file_path,
            "emotion_summary": emotion,
            "energy_level": energy,
            "status": "final"
        }
    )

    # =========================================
    # 📊 WEEKLY JSON UPDATE
    # =========================================
    # =========================================
    # 📊 WEEKLY JSON UPDATE (MONTH-BASED)
    # =========================================
    entry_data = {
        "date": today_str,
        "analysis": analysis
    }

    # 🔥 IMPORTANT: use week_start month (NOT today)
    week_month_id = today_date.strftime("%Y-%m")
    weekly_json_dir = os.path.join(
        "media/reports",
        str(user_id),
        week_month_id,
        "weekly"
    )

    os.makedirs(weekly_json_dir, exist_ok=True)

    print("🔥 UPDATING WEEKLY JSON")

    week_data = update_weekly_json(
        user_id,
        entry_data,
        weekly_json_dir   # 👈 NEW PARAM
    )

    print(f"📊 Weekly entries: {len(week_data.get('entries', []))}")

    return report_text


def process_monthly_report(user_profile, week_id, weekly_text):
    """
    Updates monthly JSON with weekly summary.
    No report generation, no calendar logic.
    """

    import os

    user_id = user_profile.user.id

    # -----------------------------------------
    # 📊 UPDATE MONTHLY JSON ONLY
    # -----------------------------------------
    weekly_entry = {
        "week": week_id,
        "summary": weekly_text
    }

    month_data = update_monthly_json(user_id, weekly_entry)

    print(f"📊 Monthly JSON updated → {len(month_data.get('entries', []))} entries")


@login_required
@csrf_exempt
def save_journal_for_date(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    text = request.POST.get("text", "")
    images = request.FILES.getlist("images")
    selected_date = request.POST.get("date")

    if not selected_date:
        return JsonResponse({"error": "Date required"}, status=400)

    if not text.strip() and not images:
        return JsonResponse({"error": "Empty journal"}, status=400)

    # ✅ FIRST: parse date
    try:
        entry_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    except:
        return JsonResponse({"error": "Invalid date format"}, status=400)

    # ✅ THEN: get user
    user_profile = UserProfile.objects.get(user=request.user)

    # 🔒 NOW safe to check lock
    is_locked = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=entry_date
    ).exists()

    if is_locked:
        return JsonResponse({"error": "Journal locked"}, status=403)

    # 🔥 OPTIONAL SAFETY: restrict to current week
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())

    if entry_date < week_start:
        return JsonResponse({"error": "Cannot edit past weeks"}, status=403)

    # =========================================
    # 🔥 CREATE / GET BLOG FOR THAT DATE
    # =========================================
    blog = Blog.objects.filter(
        user=user_profile,
        created_at__date=entry_date
    ).first()

    if not blog:
        blog = Blog.objects.create(
            user=user_profile,
            title=f"Entry {entry_date.strftime('%Y-%m-%d')}",
        )

        blog.created_at = timezone.make_aware(
            datetime.combine(entry_date, datetime.min.time())
        )
        blog.save()

    # =========================================
    # 📄 SAVE TEXT
    # =========================================
    filename = f"journal_{request.user.username}_{entry_date.strftime('%Y%m%d')}.txt"
    file_content = ContentFile(text.encode("utf-8"))

    if blog.content_file:
        blog.content_file.delete(save=False)

    blog.content_file.save(filename, file_content)
    blog.save()

    # =========================================
    # 🖼️ SAVE IMAGES
    # =========================================
    for img in images:
        JournalImage.objects.create(
            blog=blog,
            image=img
        )

    return JsonResponse({
        "message": "Journal saved (missed day)",
        "file": blog.content_file.url
    })


@login_required
def get_journal_by_date(request):
    selected_date = request.GET.get("date")

    if not selected_date:
        return JsonResponse({"error": "Date required"}, status=400)

    try:
        entry_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    except:
        return JsonResponse({"error": "Invalid date"}, status=400)

    # ✅ DEFINE THIS EARLY (FIX)
    user_profile = UserProfile.objects.get(user=request.user)

    # 🔒 LOCK CHECK
    today = timezone.localdate()

    report_exists = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=entry_date
    ).exists()

    is_locked = report_exists and entry_date < today

    # =========================================
    # FETCH BLOG
    # =========================================
    blog = Blog.objects.filter(
        user=user_profile,
        created_at__date=entry_date
    ).first()

    if not blog:
        return JsonResponse({
            "text": "",
            "images": [],
            "is_locked": is_locked
        })

    # READ TEXT
    content = ""
    if blog.content_file:
        with blog.content_file.open("r") as f:
            content = f.read()

    # GET IMAGES
    images = JournalImage.objects.filter(blog=blog)
    image_urls = [img.image.url for img in images]

    return JsonResponse({
        "text": content,
        "images": image_urls,
        "is_locked": is_locked
    })


@login_required
def get_missed_days(request):
    try:
        user_profile = UserProfile.objects.get(user=request.user)

        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())

        missed_days = []

        for i in range((today - week_start).days):
            date = week_start + timedelta(days=i)

            # 🔥 NEW LOGIC: check REPORT instead of BLOG
            report_exists = Report.objects.filter(
                user=user_profile,
                report_type="daily",
                reference_date=date
            ).exists()

            if not report_exists:
                missed_days.append(date.strftime("%Y-%m-%d"))

        return JsonResponse({"missed_days": missed_days})

    except Exception as e:
        print("❌ Missed days error:", e)
        return JsonResponse({"error": "Internal error"}, status=500)

@login_required
@csrf_exempt  # we'll refine later if needed
def personal_info_view(request):
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)

    # -----------------------
    # GET → fetch data
    # -----------------------
    if request.method == "GET":
        return JsonResponse({
            "personal_info": profile.personal_info or {}
        })

    # -----------------------
    # POST → save data
    # -----------------------
    elif request.method == "POST":
        try:
            data = json.loads(request.body)

            # Save directly (clean + flexible)
            profile.personal_info = data
            profile.save()
            # 🔥 TRACK CHANGE
            track_profile_change(profile, "personal_info", data)
            return JsonResponse({
                "message": "Personal info updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Invalid request"}, status=405)

@login_required
def delete_account_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=405)

    user = request.user
    profile = user.profile

    # 🔥 Prepare PDF buffer
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()
    content = []

    # ----------------------------
    # 📓 Journals
    # ----------------------------
    blogs = Blog.objects.filter(user=profile)

    for blog in blogs:
        try:
            with blog.content_file.open("r") as f:
                text = f.read()

            content.append(Paragraph(f"<b>Journal - {blog.created_at}</b>", styles["Heading3"]))
            content.append(Spacer(1, 10))

            # Split safely into lines (prevents PDF corruption)
            for line in text.split("\n"):
                content.append(Paragraph(line, styles["Normal"]))

            content.append(Spacer(1, 20))

        except Exception as e:
            print("Blog read error:", e)
            continue

    # ----------------------------
    # 📊 Reports
    # ----------------------------
    reports = Report.objects.filter(user=profile)

    for report in reports:
        try:
            if os.path.exists(report.file_path):
                with open(report.file_path, "r") as f:
                    text = f.read()

                content.append(Paragraph(f"<b>Report - {report.reference_date}</b>", styles["Heading3"]))
                content.append(Spacer(1, 10))

                for line in text.split("\n"):
                    content.append(Paragraph(line, styles["Normal"]))

                content.append(Spacer(1, 20))

        except Exception as e:
            print("Report read error:", e)
            continue

    # ----------------------------
    # 🧾 Build PDF safely
    # ----------------------------
    try:
        doc.build(content)
        buffer.seek(0)
        pdf = buffer.read()
    except Exception as e:
        print("PDF generation failed:", e)
        return JsonResponse({"error": "Failed to generate PDF"}, status=500)
    finally:
        buffer.close()

    # ----------------------------
    # 🗑️ Delete MEDIA FILES
    # ----------------------------

    # Delete blog files
    for blog in blogs:
        try:
            if blog.content_file:
                blog.content_file.delete(save=False)
        except Exception as e:
            print("Blog file delete error:", e)

    # Delete report files
    for report in reports:
        try:
            if os.path.exists(report.file_path):
                os.remove(report.file_path)
        except Exception as e:
            print("Report file delete error:", e)

    # Delete profile files
    try:
        if profile.profile_picture:
            profile.profile_picture.delete(save=False)
    except Exception as e:
        print("Profile picture delete error:", e)

    try:
        if profile.goalsheet_file:
            profile.goalsheet_file.delete(save=False)
    except Exception as e:
        print("Goalsheet delete error:", e)

    # ----------------------------
    # 🧨 Delete USER + DB records
    # ----------------------------
    user.delete()

    # ----------------------------
    # 📄 Return PDF
    # ----------------------------
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="your_data.pdf"'

    return response

@login_required
def download_blog_pdf(request, blog_id):
    try:
        blog = Blog.objects.get(id=blog_id, user=request.user.profile)

        # Read journal content
        if not blog.content_file:
            return HttpResponse("No content found", status=404)

        file_path = blog.content_file.path
        if not os.path.exists(file_path):
            return HttpResponse("File missing", status=404)

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # User name
        user_name = request.user.profile.full_name or request.user.username

        # Create PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer)

        styles = getSampleStyleSheet()
        elements = []

        # 🔥 First Page Title
        elements.append(Paragraph(f"{user_name}'s Journal", styles['Title']))
        elements.append(Spacer(1, 20))
        elements.append(PageBreak())

        # 🔥 Journal Title
        elements.append(Paragraph(blog.title or "Untitled Journal", styles['Heading2']))
        elements.append(Spacer(1, 12))

        # 🔥 Content
        for line in content.split("\n"):
            elements.append(Paragraph(line, styles['Normal']))
            elements.append(Spacer(1, 8))

        # 🔥 IMAGE BLOCK
        if blog.images.exists():
            elements.append(Spacer(1, 20))
            elements.append(Paragraph("Images", styles['Heading3']))
            elements.append(Spacer(1, 10))

            for img in blog.images.all():
                try:
                    img_path = img.image.path

                    if not os.path.exists(img_path):
                        continue

                    image = Image(img_path)

                    # 🔥 Maintain aspect ratio
                    max_width = 400
                    image.drawWidth = max_width
                    image.drawHeight = max_width * (image.imageHeight / image.imageWidth)

                    elements.append(image)
                    elements.append(Spacer(1, 15))

                except Exception as e:
                    print(f"[ERROR] Image load failed: {e}")
                    continue

        doc.build(elements)
        buffer.seek(0)

        # 🔥 File name with username
        filename = f"{user_name}_journal.pdf"

        return FileResponse(buffer, as_attachment=True, filename=filename)

    except Blog.DoesNotExist:
        return HttpResponse("Blog not found", status=404)

@login_required
def download_bulk_blogs_pdf(request):    
    user_profile = request.user.profile
    blogs = Blog.objects.filter(user=user_profile)

    download_type = request.GET.get("type")
    month = request.GET.get("month")
    year = request.GET.get("year")

    # 🔥 FILTER LOGIC
    if download_type == "month" and month and year:
        blogs = blogs.filter(
            created_at__year=year,
            created_at__month=int(month) + 1  # JS month is 0-based
        )

    elif download_type == "year" and year:
        blogs = blogs.filter(created_at__year=year)

    blogs = blogs.order_by("created_at")

    if not blogs.exists():
        return HttpResponse("No journals found", status=404)

    # 🔥 PDF SETUP
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    elements = []

    user_name = request.user.profile.full_name or request.user.username

    # 🔥 FIRST PAGE
    elements.append(Paragraph(f"{user_name}'s Journal Archive", styles['Title']))
    elements.append(Spacer(1, 20))
    elements.append(PageBreak())

    # 🔥 LOOP BLOGS
    for blog in blogs:
        # Title
        elements.append(Paragraph(blog.title or "Untitled", styles['Heading2']))
        elements.append(Spacer(1, 10))

        # Read content
        try:
            if blog.content_file and os.path.exists(blog.content_file.path):
                with open(blog.content_file.path, "r", encoding="utf-8") as f:
                    content = f.read()
            else:
                content = "(No content)"
        except:
            content = "(Error reading content)"

        for line in content.split("\n"):
            elements.append(Paragraph(line, styles['Normal']))
            elements.append(Spacer(1, 6))

        # Images
        if blog.images.exists():
            elements.append(Spacer(1, 10))
            for img in blog.images.all():
                try:
                    if os.path.exists(img.image.path):
                        image = Image(img.image.path)
                        max_width = 400
                        image.drawWidth = max_width
                        image.drawHeight = max_width * (image.imageHeight / image.imageWidth)

                        elements.append(image)
                        elements.append(Spacer(1, 10))
                except:
                    continue

        elements.append(PageBreak())

    doc.build(elements)
    buffer.seek(0)

    filename = f"{user_name}_journals.pdf"

    return FileResponse(buffer, as_attachment=True, filename=filename)


import json, random
from datetime import timedelta
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import OTP
from django.core.mail import send_mail



from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.conf import settings

@csrf_exempt
def send_otp(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    email = data.get("email", "").strip().lower()
    purpose = data.get("purpose")

    if not email or not purpose:
        return JsonResponse({"error": "Missing fields"}, status=400)

    # ✅ Validate email
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"error": "Invalid email"}, status=400)

    # ✅ Rate limit (30 sec cooldown)
    recent = OTP.objects.filter(
        email=email,
        purpose=purpose,
        created_at__gte=timezone.now() - timedelta(seconds=30)
    ).exists()

    if recent:
        return JsonResponse({"error": "Please wait before requesting another OTP"}, status=429)

    # 🔥 delete old OTPs
    OTP.objects.filter(email=email, purpose=purpose).delete()

    otp = str(random.randint(100000, 999999))
    expires_at = timezone.now() + timedelta(minutes=5)

    OTP.objects.create(
        email=email,
        otp=otp,
        purpose=purpose,
        expires_at=expires_at
    )

    message = f"""Your OTP Code

{otp}

This code will expire in 5 minutes.

If you did not request this, please ignore this email.

— The Chain
"""

    try:
        send_mail(
            subject="The Chain - Your OTP Code",
            message=message,
            from_email="noreply@thechain.site",
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception as e:
        print(f"❌ Email send failed: {e}", flush=True)
        return JsonResponse({"error": "Failed to send OTP email"}, status=500)

    print(f"🔥 OTP sent to {email} [{purpose}]", flush=True)

    return JsonResponse({"success": True})


@csrf_exempt
def verify_otp(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    email = data.get("email")
    otp = data.get("otp")
    purpose = data.get("purpose")

    record = OTP.objects.filter(
        email=email,
        otp=otp,
        purpose=purpose,
        is_used=False
    ).last()

    if not record:
        return JsonResponse({"valid": False})

    if record.expires_at < timezone.now():
        return JsonResponse({"valid": False, "message": "expired"})

    record.is_used = True
    record.save()

    return JsonResponse({"valid": True})