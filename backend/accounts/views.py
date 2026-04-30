# 🔹 Django core
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse, FileResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.core.cache import cache
from .models import CommunityInterest
from .models import DailyAIUsage
from .models import DailyAIUsage






# 🔹 Models
from .models import (
    CustomUser, UserProfile, Blog, Library,
    JournalImage, Report, OTP
)

# 🔹 Internal modules
from .llm_processor import (
    process_goalsheet_text,
    rephrase_text_with_ollama,
    analyze_goalsheet_for_books,
    generate_books_from_goalsheet,
    generate_book_takeaways,
    analyze_journal_entry,
    generate_daily_report,
    generate_monthly_report
)
from accounts.profiletracker import track_profile_change

from .account_cleanup import (
    collect_user_data,
    generate_user_pdf,
    delete_user_data
)
from accounts.security import encrypt_text, safe_decrypt

# 🔹 Google Auth
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

# 🔹 Third-party
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader

# 🔹 Standard library
import os
import io
import json
import re
import logging
import random
from datetime import date, datetime, timedelta
from urllib.parse import urlparse
from io import BytesIO

# 🔹 External requests
import requests



def home_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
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

def download_view(request):
    return render(request, 'accounts/download.html')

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


# Check Username (case-insensitive)
def check_username(request):
    username = request.GET.get('username')
    if not username:
        return JsonResponse({"error": "Username is required"}, status=400)

    exists = CustomUser.objects.filter(username__iexact=username).exists()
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
        }
    )

    return JsonResponse({"message": "User registered successfully"}, status=201)

@csrf_exempt
def verify_password(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    data = json.loads(request.body)
    user_input = data.get("user")
    password = data.get("password")

    user = None

    # 🔥 Case-insensitive username lookup
    if user_input:
        user = CustomUser.objects.filter(username__iexact=user_input).first()

    # 🔥 If not found, try email (also case-insensitive)
    if not user and user_input:
        user = CustomUser.objects.filter(email__iexact=user_input).first()

    if not user:
        return JsonResponse({"valid": False, "message": "Invalid username/email"})

    if check_password(password, user.password):
        login(request, user)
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
        "profile_picture": profile.profile_picture.url if profile and profile.profile_picture else '',
    }
    return render(request, 'accounts/settings.html', context)




def logout_view(request):
    logout(request)  # Clear session and auth info
    return redirect('/signin/')  # Redirect to sign-in page

@login_required(login_url='/signin/')
@csrf_exempt
def upload_profile_picture(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    user = request.user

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

    # 🔥 DELETE OLD FILE (important for S3)
    if profile.profile_picture:
        profile.profile_picture.delete(save=False)

    # 🔥 LET DJANGO HANDLE STORAGE (THIS IS THE FIX)
    profile.profile_picture.save(file.name, file)

    profile.save()

    return JsonResponse({
        "profile_picture": profile.profile_picture.url
    })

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

        if not username:
            return JsonResponse({"success": False, "message": "No data to update"}, status=400)

        user = request.user
        profile = UserProfile.objects.get(user=user)

        # Update username
        if username and username != user.username:
            if CustomUser.objects.filter(username=username).exclude(id=user.id).exists():
                return JsonResponse({"success": False, "message": "Username already taken"}, status=400)
            user.username = username
            user.save()



        # 🔥🔥🔥 CACHE INVALIDATION (SAFE + FUTURE-PROOF)
        user_id = user.id

        cache.delete(f"daily_reports_{user_id}")
        cache.delete(f"monthly_reports_{user_id}")

        return JsonResponse({
            "success": True,
            "message": "Profile updated successfully",
            "username": user.username,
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

    blog, created = Blog.objects.get_or_create(
        user=user_profile,
        created_at__date=today,
        defaults={
            "title": f"Entry {today.strftime('%Y-%m-%d')}",
        }
    )

    # ---------- SAVE TEXT ----------
    filename = f"journal_{request.user.username}_{today.strftime('%Y%m%d')}.txt"
    encrypted = encrypt_text(text)
    file_content = ContentFile(encrypted)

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

    # 🔥🔥🔥 CACHE INVALIDATION (CRITICAL)
    user_id = request.user.id

    cache.delete(f"today_journal_{user_id}")
    cache.delete(f"blogs_{user_id}")
    cache.delete(f"daily_reports_{user_id}")

    return JsonResponse({
        "message": "Journal saved",
        "file": blog.content_file.url
    })

def blogs(request):
    return render(request, "accounts/blog.html")

@login_required
def get_blogs(request):
    user = request.user

    # 🔥 NEW
    month = request.GET.get("month")
    year = request.GET.get("year")

    cache_key = f"blogs_{user.id}_{month}_{year}"

    # ✅ 1. RETURN CACHE IF AVAILABLE
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse(cached)

    user_profile = UserProfile.objects.get(user=user)

    # ✅ BASE QUERY
    blogs = Blog.objects.filter(user=user_profile)

    # 🔥 NEW: apply filter
    # 🔥 SAFE FILTER
    if month and year:
        try:
            month_int = int(month)
            year_int = int(year)

            blogs = blogs.filter(
                created_at__month=month_int,
                created_at__year=year_int
            )

        except (ValueError, TypeError):
            print(f"[WARN] Invalid filter received → month={month}, year={year}")
            # 🔥 fallback: DO NOT filter
            pass

    blogs = blogs.prefetch_related("images").order_by("-created_at")[:31]

    data = []

    for blog in blogs:
        preview_text = "(Preview unavailable)"

        if blog.content_file and blog.content_file.name:
            try:
                with blog.content_file.open("rb") as f:
                    raw = f.read()

                text = safe_decrypt(raw)

                if not text or not text.strip():
                    try:
                        text = raw.decode("utf-8", errors="ignore")
                    except:
                        continue

                preview_text = text[:200].replace("\n", " ")

            except Exception as e:
                print(f"[ERROR] Preview read failed for {blog.title}: {e}")
                continue

        else:
            continue

        image_urls = [img.image.url for img in blog.images.all()]

        data.append({
            "id": blog.id,
            "title": blog.title,
            "date": blog.created_at.strftime("%Y-%m-%d"),
            "preview": preview_text,
            "images": image_urls,
        })

    response = {"blogs": data}

    cache.set(cache_key, response, timeout=300)

    return JsonResponse(response)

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
        image_path = parsed.path.lstrip("/")

        # 🔥 REMOVE 'media/' prefix if present (S3 fix)
        if image_path.startswith("media/"):
            image_path = image_path[len("media/"):]

        image = JournalImage.objects.filter(
            blog__user__user=request.user,
            image=image_path
        ).first()

        # fallback
        if not image:
            image = JournalImage.objects.filter(
                blog__user__user=request.user,
                image__icontains=os.path.basename(image_path)
            ).first()

        if not image:
            return JsonResponse({"error": "Image not found"}, status=404)

        # ✅ delete from S3
        image.image.delete(save=False)
        image.delete()

        # 🔥🔥🔥 CACHE INVALIDATION (CRITICAL)
        user_id = request.user.id

        cache.delete(f"today_journal_{user_id}")
        # 🔥 CLEAR ALL POSSIBLE BLOG CACHE KEYS
        cache.delete(f"blogs_{user_id}_None_None")

        for m in range(1, 13):
            for y in range(2024, 2030):  # adjust range if needed
                cache.delete(f"blogs_{user_id}_{m}_{y}")

        return JsonResponse({"success": True})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
    
    
@login_required
def get_today_journal(request):
    user = request.user
    cache_key = f"today_journal_{user.id}"

    # ✅ 1. CACHE CHECK
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse(cached)

    user_profile = UserProfile.objects.get(user=user)
    today = timezone.localdate()

    # ✅ 2. CHECK LOCK STATUS
    is_locked = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=today
    ).exists()

    # ✅ 3. FETCH BLOG WITH IMAGES (prefetch to avoid extra queries)
    blog = (
        Blog.objects.filter(user=user_profile, created_at__date=today)
        .prefetch_related("images")
        .first()
    )

    content = ""
    image_urls = []

    if blog:
        try:
            if blog.content_file:
                with blog.content_file.open("rb") as f:
                    raw = f.read()

                content = safe_decrypt(raw)

                # fallback safety
                if not content or not content.strip():
                    try:
                        content = raw.decode("utf-8", errors="ignore")
                    except:
                        content = ""

        except Exception as e:
            print("❌ Error reading today's journal:", e)
            content = ""

        image_urls = [img.image.url for img in blog.images.all()]

    response = {
        "text": content,
        "images": image_urls,
        "is_locked": is_locked
    }

    # ✅ 4. CACHE RESULT (shorter time because this changes often)
    cache.set(cache_key, response, timeout=60)  # 1 minute

    return JsonResponse(response)

    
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

        today = timezone.localdate()

        usage, _ = DailyAIUsage.objects.get_or_create(
            user=request.user,
            date=today
        )

        # 🔒 LIMIT CHECK
        if usage.rephrase_count >= 3:
            return JsonResponse({
                "error": "Daily limit reached",
                "limit_reached": True
            }, status=403)

        # 🤖 AI CALL
        rephrased_output = rephrase_text_with_ollama(text)

        if not rephrased_output:
            return JsonResponse({"error": "LLM failed"}, status=500)

        # 🔥 Increment
        usage.rephrase_count += 1
        usage.save()

        return JsonResponse({
            "rephrased": rephrased_output,
            "remaining": 3 - usage.rephrase_count
        })

    except Exception as e:
        print(f"Error: {e}")
        return JsonResponse({"error": "Internal error"}, status=500)


@login_required
def rephrase_status(request):
    today = timezone.localdate()

    usage, _ = DailyAIUsage.objects.get_or_create(
        user=request.user,
        date=today
    )

    return JsonResponse({
        "used": usage.rephrase_count,
        "remaining": max(0, 3 - usage.rephrase_count)
    })

@login_required
@csrf_exempt
def save_goalsheet(request):
    if request.method == "POST":
        data = json.loads(request.body)
        text = data.get("text", "").strip()
        no_ai = data.get("no_ai", False)

        if not text:
            return JsonResponse({"error": "Empty goalsheet"}, status=400)

        user_profile = UserProfile.objects.get(user=request.user)

        today = timezone.localdate()
        usage, _ = DailyAIUsage.objects.get_or_create(
            user=request.user,
            date=today
        )

        # 🔒 LIMIT ONLY FOR AI
        if not no_ai and usage.goalsheet_count >= 3:
            return JsonResponse({
                "error": "Daily limit reached",
                "limit_reached": True
            }, status=403)

        # ===== PROCESS =====
        if no_ai:
            final_text = text
            processed_text = None
        else:
            try:
                processed_text = process_goalsheet_text(text)
                if not processed_text or "Values:" not in processed_text:
                    processed_text = None
            except Exception as e:
                print(f"⚠️ LLM failed: {e}")
                processed_text = None

            final_text = processed_text if processed_text else text

            # 🔥 increment only for AI
            usage.goalsheet_count += 1
            usage.save()

        # ===== SAVE FILE =====
        filename = f"goalsheet_{request.user.username}.txt"
        file_content = ContentFile(final_text.encode("utf-8"))

        if user_profile.goalsheet_file:
            user_profile.goalsheet_file.delete(save=False)

        user_profile.goalsheet_file.save(filename, file_content)
        user_profile.save()

        track_profile_change(user_profile, "goalsheet", final_text)

        # ===== CACHE CLEAR =====
        user_id = request.user.id
        cache.delete(f"goalsheet_{user_id}")
        cache.delete(f"monthly_reports_{user_id}")
        cache.delete(f"daily_reports_{user_id}")
        cache.delete(f"library_{user_id}")

        # ===== RESPONSE =====
        if no_ai:
            return JsonResponse({
                "message": "✅ Goalsheet saved without AI processing.",
                "text": final_text
            })

        remaining = 3 - usage.goalsheet_count

        if processed_text:
            return JsonResponse({
                "message": f"✅ Goalsheet processed ({remaining} left today)",
                "text": processed_text,
                "remaining": remaining
            })
        else:
            return JsonResponse({
                "message": f"⚠️ AI failed. Raw saved ({remaining} left today)",
                "text": text,
                "remaining": remaining
            })

    return JsonResponse({"error": "Invalid method"}, status=405)


@login_required
def goalsheet_status(request):
    today = timezone.localdate()

    usage, _ = DailyAIUsage.objects.get_or_create(
        user=request.user,
        date=today
    )

    return JsonResponse({
        "used": usage.goalsheet_count,
        "remaining": max(0, 3 - usage.goalsheet_count)
    })



@login_required
def get_goalsheet(request):
    user = request.user
    cache_key = f"goalsheet_{user.id}"

    # ✅ 1. CHECK CACHE
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse(cached)

    user_profile = UserProfile.objects.get(user=user)

    content = None

    if user_profile.goalsheet_file:
        try:
            with user_profile.goalsheet_file.open("rb") as f:
                content = io.TextIOWrapper(
                    f,
                    encoding="utf-8",
                    errors="ignore"
                ).read()

        except Exception as e:
            print(f"⚠️ Error reading goalsheet: {e}")
            content = "(Error reading goalsheet file.)"

    response = {"text": content}

    # ✅ 2. CACHE RESULT
    cache.set(cache_key, response, timeout=300)  # 5 minutes

    return JsonResponse(response)

@login_required
def generate_library(request):
    try:
        user = request.user
        user_id = user.id
        cache_key = f"library_{user_id}"

        # ✅ 1. CHECK DJANGO CACHE FIRST
        cached = cache.get(cache_key)
        if cached:
            return JsonResponse({
                "books": cached,
                "from_cache": True
            })

        user_profile = UserProfile.objects.get(user=user)
        library, created = Library.objects.get_or_create(user=user_profile)

        # ✅ 2. DB CACHE (books_json)
        if library.books_json and not created:
            cache.set(cache_key, library.books_json, timeout=86400)  # 1 day
            return JsonResponse({
                "books": library.books_json,
                "from_cache": True
            })

        # --- Read goalsheet ---
        goalsheet_text = None
        if user_profile.goalsheet_file:
            try:
                with user_profile.goalsheet_file.open("rb") as f:
                    goalsheet_text = io.TextIOWrapper(
                        f,
                        encoding="utf-8",
                        errors="ignore"
                    ).read()
            except Exception as e:
                print(f"⚠️ Error reading goalsheet: {e}")

        if not goalsheet_text:
            return JsonResponse({"error": "No goalsheet found for this user."}, status=400)

        # --- LLM CALL ---
        books = generate_books_from_goalsheet(goalsheet_text)

        if not books:
            return JsonResponse({"error": "No valid book titles found or AI failed."}, status=500)

        # ✅ SAVE DB CACHE
        library.books_json = books

        formatted_text = "📚 Personalized Library\n\n"
        for i, book in enumerate(books, start=1):
            formatted_text += f"{i}. {book['title']}\n"

        filename = f"library_{user.username}.txt"
        file_content = ContentFile(formatted_text.encode("utf-8"))

        if library.library_file:
            library.library_file.delete(save=False)

        library.library_file.save(filename, file_content)
        library.save()

        # ✅ SAVE DJANGO CACHE
        cache.set(cache_key, books, timeout=86400)

        return JsonResponse({
            "books": books,
            "from_cache": False
        })

    except Exception as e:
        print(f"❌ Library generation failed: {e}")
        return JsonResponse({"error": str(e)}, status=500)



@login_required
def refresh_library(request):
    user = request.user
    user_id = user.id

    user_profile = UserProfile.objects.get(user=user)
    library, _ = Library.objects.get_or_create(user=user_profile)

    # ❌ Clear DB cache
    library.books_json = None

    if library.library_file:
        library.library_file.delete(save=False)

    library.save()

    # 🔥 CLEAR DJANGO CACHE
    from django.core.cache import cache
    cache.delete(f"library_{user_id}")

    # 🔄 regenerate
    return generate_library(request)


@login_required
@csrf_exempt
def get_book_takeaways(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    # ✅ Safe JSON parsing
    try:
        data = json.loads(request.body)
    except:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    title = data.get("title", "").strip()

    if not title:
        return JsonResponse({"error": "Book title missing."}, status=400)

    # ✅ Normalize title (important for cache consistency)
    safe_title = re.sub(r'[^a-zA-Z0-9_-]', '_', title.lower())

    # ✅ Better cache key
    cache_key = f"book_takeaways_{request.user.id}_{safe_title}_{date.today()}"

    # ✅ Check cache
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse({
            "takeaways": cached,
            "from_cache": True
        })

    # 🚨 LLM CALL (slow path)
    takeaways = generate_book_takeaways(title)

    if not takeaways:
        return JsonResponse({"error": "Failed to generate takeaways."}, status=500)

    # ✅ Cache for 24 hours
    cache.set(cache_key, takeaways, timeout=86400)

    return JsonResponse({
        "takeaways": takeaways,
        "from_cache": False
    })



@login_required
def get_daily_reports(request):
    user = request.user

    # 🔥 NEW: read filters
    month = request.GET.get("month")
    year = request.GET.get("year")

    cache_key = f"daily_reports_{user.id}_{month}_{year}"

    # ✅ 1. CACHE CHECK
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse(cached, safe=False)

    user_profile = user.profile

    # ✅ 2. BASE QUERY (UNCHANGED)
    reports = Report.objects.filter(
        user=user_profile,
        report_type="daily"
    )

    # 🔥 NEW: apply filter only if provided
    if month and year:
        reports = reports.filter(
            reference_date__month=int(month),
            reference_date__year=int(year)
        )

    reports = reports.order_by("-reference_date")[:31]  # 🔥 safe cap

    data = []

    for report in reports:
        file_path = report.file_path

        if file_path.startswith("media/"):
            file_path = file_path[len("media/"):]

        try:
            with default_storage.open(file_path, "rb") as f:
                raw = f.read()

            content = safe_decrypt(raw)

            if not content or not content.strip():
                content = raw.decode("utf-8", errors="ignore")

        except Exception as e:
            print("❌ Error reading file:", e)
            continue

        data.append({
            "title": str(report.reference_date),
            "reference_date": str(report.reference_date),
            "preview": content[:200] + "...",
            "full_text": content,
            "status": report.status or "final"
        })

    cache.set(cache_key, data, timeout=300)

    return JsonResponse(data, safe=False)



@login_required
def get_monthly_reports(request):
    user = request.user

    # 🔥 NEW
    year = request.GET.get("year")

    cache_key = f"monthly_reports_{user.id}_{year}"

    # ✅ 1. CACHE CHECK
    cached = cache.get(cache_key)
    if cached:
        return JsonResponse(cached, safe=False)

    user_profile = user.profile

    # ✅ BASE QUERY
    reports = Report.objects.filter(
        user=user_profile,
        report_type="monthly"
    )

    # 🔥 NEW: filter by year
    if year:
        reports = reports.filter(reference_date__year=int(year))

    reports = reports.order_by("-reference_date")[:12]  # 🔥 12 months max

    response_data = []

    for report in reports:
        full_text = ""
        file_path = report.file_path

        if file_path.startswith("media/"):
            file_path = file_path[len("media/"):]

        try:
            with default_storage.open(file_path, "rb") as f:
                raw = f.read()

            full_text = safe_decrypt(raw)

            if not full_text or not full_text.strip():
                full_text = raw.decode("utf-8", errors="ignore")

        except Exception as e:
            print("❌ Monthly read error:", e)
            full_text = "Error loading report."

        response_data.append({
            "title": f"Month of {report.reference_date.strftime('%B %Y')}",
            "reference_date": str(report.reference_date),
            "preview": full_text[:150] + "...",
            "full_text": full_text,
            "status": report.status
        })

    cache.set(cache_key, response_data, timeout=600)

    return JsonResponse(response_data, safe=False)


@login_required
@csrf_exempt
@require_POST
def generate_report_now(request):
    print("🔥 GENERATE VIEW HIT")

    user = request.user
    user_id = user.id
    user_profile = user.profile
    today = timezone.localdate()

    blog = Blog.objects.filter(
        user=user_profile,
        created_at__date=today
    ).order_by("-created_at").first()

    if not blog:
        return JsonResponse({"error": "No journal found"}, status=400)

    journal_text = ""

    if blog.content_file:
        try:
            with blog.content_file.open("rb") as f:
                raw = f.read()

            journal_text = safe_decrypt(raw)

            if not journal_text or not journal_text.strip():
                journal_text = raw.decode("utf-8", errors="ignore")

        except Exception as e:
            print("⚠ Error reading journal file:", e)

    has_images = blog.images.exists()

    if not journal_text and not has_images:
        return JsonResponse(
            {"error": "Journal is empty (no text or images)"},
            status=400
        )

    if not journal_text and has_images:
        journal_text = "User uploaded images but did not write any text. Reflect on possible emotional or behavioral intent behind this."

    elif journal_text and has_images:
        journal_text += "\n\n(Note: The user also attached images to this journal entry.)"

    report_text = process_journal_and_generate_report(
        user_profile,
        journal_text,
    )

    if not report_text:
        return JsonResponse(
            {"error": "Report generation failed"},
            status=500
        )

    # 🔥🔥🔥 CACHE INVALIDATION (CRITICAL)
    cache.delete(f"daily_reports_{user_id}")
    cache.delete(f"monthly_reports_{user_id}")
    cache.delete(f"today_journal_{user_id}")  # lock state may change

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

    from django.utils import timezone
    import json

    user_id = user_profile.user.id

    now = timezone.localtime()
    today_date = now.date()
    today_str = today_date.strftime("%Y-%m-%d")

    year = today_date.strftime("%Y")
    month_id = today_date.strftime("%Y-%m")

    base_path = f"reports/{user_id}/{year}/{month_id}"

    daily_path = f"{base_path}/daily/{today_str}.txt"
    daily_json_path = f"{base_path}/daily/json/{today_str}.json"
    monthly_json_path = f"{base_path}/processed/{month_id}.json"

    # =========================
    # LOAD MONTH CONTEXT
    # =========================
    month_context = None

    if default_storage.exists(monthly_json_path):
        try:
            with default_storage.open(monthly_json_path, "r") as f:
                monthly_data = json.load(f)

            month_context = monthly_data.get("entries", [])
            if month_context:
                month_context = month_context[-10:]

        except Exception as e:
            print("⚠️ Failed to load processed JSON:", e)

    # =========================
    # LLM PROCESSING
    # =========================
    try:
        analysis = analyze_journal_entry(journal_text)

        report_text = generate_daily_report(
            journal_text,
            analysis,
            month_context
        )

    except Exception as e:
        print("❌ LLM failed:", e)
        return None

    # =========================
    # SAVE DAILY TEXT
    # =========================
    try:
        encrypted = encrypt_text(report_text)

        if default_storage.exists(daily_path):
            default_storage.delete(daily_path)

        default_storage.save(
            daily_path,
            ContentFile(encrypted)
        )

    except Exception as e:
        print("❌ Failed to save report:", e)
        return None

    # =========================
    # SAVE DAILY JSON
    # =========================
    if default_storage.exists(daily_json_path):
        default_storage.delete(daily_json_path)

    default_storage.save(
        daily_json_path,
        ContentFile(json.dumps({
            "date": today_str,
            "analysis": analysis
        }, indent=2))
    )

    # =========================
    # UPDATE MONTHLY JSON
    # =========================
    try:
        if default_storage.exists(monthly_json_path):
            with default_storage.open(monthly_json_path, "r") as f:
                monthly_data = json.load(f)
        else:
            monthly_data = {
                "month": month_id,
                "entries": []
            }

        existing_dates = {e["date"] for e in monthly_data["entries"]}

        if today_str not in existing_dates:
            monthly_data["entries"].append({
                "date": today_str,
                "analysis": analysis
            })

            monthly_data["entries"] = sorted(
                monthly_data["entries"],
                key=lambda x: x["date"]
            )

            if default_storage.exists(monthly_json_path):
                default_storage.delete(monthly_json_path)

            default_storage.save(
                monthly_json_path,
                ContentFile(json.dumps(monthly_data, indent=2))
            )

    except Exception as e:
        print("❌ Monthly JSON update failed:", e)

    # =========================
    # SAVE TO DB
    # =========================
    emotion = (analysis.get("emotion") or "")[:100]
    energy = (analysis.get("energy_level") or "")[:50]

    Report.objects.update_or_create(
        user=user_profile,
        report_type="daily",
        reference_date=today_date,
        defaults={
            "file_path": daily_path,
            "emotion_summary": emotion,
            "energy_level": energy,
            "status": "final"
        }
    )

    print("✅ Daily report + JSON saved to S3")
    # 🔥 CACHE INVALIDATION
    cache.delete(f"daily_reports_{user_id}")
    cache.delete(f"monthly_reports_{user_id}")
    cache.delete(f"today_journal_{user_id}")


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

    try:
        entry_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    except:
        return JsonResponse({"error": "Invalid date format"}, status=400)

    user_profile = UserProfile.objects.get(user=request.user)

    is_locked = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=entry_date
    ).exists()

    if is_locked:
        return JsonResponse({"error": "Journal locked"}, status=403)

    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())

    if entry_date < week_start:
        return JsonResponse({"error": "Cannot edit past weeks"}, status=403)

    # =========================================
    # 🔥 CREATE / GET BLOG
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
    encrypted = encrypt_text(text)
    file_content = ContentFile(encrypted)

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

    # 🔥🔥🔥 CACHE INVALIDATION (CRITICAL)
    user_id = request.user.id

    cache.delete(f"blogs_{user_id}")            # blog list changes
    cache.delete(f"daily_reports_{user_id}")    # past reports affected
    cache.delete(f"monthly_reports_{user_id}")  # aggregates affected

    # ⚠️ only clear today_journal if editing today
    if entry_date == today:
        cache.delete(f"today_journal_{user_id}")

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

    user_profile = UserProfile.objects.get(user=request.user)

    today = timezone.localdate()

    report_exists = Report.objects.filter(
        user=user_profile,
        report_type="daily",
        reference_date=entry_date
    ).exists()

    is_locked = report_exists and entry_date < today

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

    content = ""

    if blog.content_file and blog.content_file.name:
        try:
            with blog.content_file.open("rb") as f:   # ✅ FIXED
                raw = f.read()
                print("RAW SAMPLE:", raw[:50])
                content = safe_decrypt(raw)
                print("DECRYPTED:", content[:50] if content else "EMPTY")

            # 🔥 fallback safety
            if not content or not content.strip():
                try:
                    content = raw.decode("utf-8", errors="ignore")
                except:
                    content = ""

        except Exception as e:
            print("❌ Error reading journal by date:", e)
            content = ""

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
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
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
@csrf_exempt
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

            profile.personal_info = data
            profile.save()

            # 🔥 TRACK CHANGE
            track_profile_change(profile, "personal_info", data)

            # 🔥🔥🔥 CACHE INVALIDATION (SAFE + FUTURE-PROOF)
            user_id = request.user.id

            cache.delete(f"daily_reports_{user_id}")
            cache.delete(f"monthly_reports_{user_id}")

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

    try:
        user = request.user

        # 🔥 STEP 1: Collect all user data
        data = collect_user_data(user)

        # 🔥 STEP 2: Generate PDF FIRST
        pdf = generate_user_pdf(data)

        if not pdf:
            return JsonResponse({"error": "PDF generation failed"}, status=500)

        # 🔥 STEP 3: Delete user data
        delete_user_data(data)

        # 🔥 STEP 4: Return PDF
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="your_data.pdf"'

        return response

    except Exception as e:
        print("❌ Delete flow failed:", e)
        return JsonResponse({"error": "Delete failed"}, status=500)

@login_required
def download_blog_pdf(request, blog_id):
    try:
        blog = Blog.objects.get(id=blog_id, user=request.user.profile)

        if not blog.content_file:
            return HttpResponse("No content found", status=404)

        # ✅ S3-safe read
        try:
            with blog.content_file.open("rb") as f:
                raw = f.read()
        except Exception:
            return HttpResponse("File missing", status=404)

        content = safe_decrypt(raw)

        # fallback safety
        if not content or not content.strip():
            content = raw.decode("utf-8", errors="ignore")

        user_name = request.user.profile.full_name or request.user.username

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer)

        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(f"{user_name}'s Journal", styles['Title']))
        elements.append(Spacer(1, 20))
        elements.append(PageBreak())

        elements.append(Paragraph(blog.title or "Untitled Journal", styles['Heading2']))
        elements.append(Spacer(1, 12))

        for line in content.split("\n"):
            elements.append(Paragraph(line, styles['Normal']))
            elements.append(Spacer(1, 8))

        # =========================
        # 🖼️ IMAGES (S3-safe)
        # =========================
        if blog.images.exists():
            elements.append(Spacer(1, 20))
            elements.append(Paragraph("Images", styles['Heading3']))
            elements.append(Spacer(1, 10))

            for img in blog.images.all():
                try:
                    # ✅ read image from S3
                    with img.image.open("rb") as img_file:
                        img_bytes = img_file.read()

                    img_buffer = BytesIO(img_bytes)

                    image = Image(img_buffer)

                    max_width = 400
                    image.drawWidth = max_width
                    image.drawHeight = max_width * (image.imageHeight / image.imageWidth)

                    elements.append(image)
                    elements.append(Spacer(1, 15))

                except Exception as e:
                    print("⚠️ Image load failed:", e)
                    continue

        doc.build(elements)
        buffer.seek(0)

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

    if download_type == "month" and month and year:
        blogs = blogs.filter(
            created_at__year=year,
            created_at__month=int(month) + 1
        )

    elif download_type == "year" and year:
        blogs = blogs.filter(created_at__year=year)

    blogs = blogs.order_by("created_at")

    if not blogs.exists():
        return HttpResponse("No journals found", status=404)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    elements = []

    user_name = request.user.profile.full_name or request.user.username

    elements.append(Paragraph(f"{user_name}'s Journal Archive", styles['Title']))
    elements.append(Spacer(1, 20))
    elements.append(PageBreak())

    for blog in blogs:
        elements.append(Paragraph(blog.title or "Untitled", styles['Heading2']))
        elements.append(Spacer(1, 10))

        content = "(No content)"

        # =========================
        # 🧠 CONTENT (S3-safe)
        # =========================
        try:
            if blog.content_file:
                with blog.content_file.open("rb") as f:
                    raw = f.read()

                content = safe_decrypt(raw)

                if not content or not content.strip():
                    content = raw.decode("utf-8", errors="ignore")

        except Exception as e:
            print("❌ Error reading blog:", e)
            content = "(Error reading content)"

        for line in content.split("\n"):
            elements.append(Paragraph(line, styles['Normal']))
            elements.append(Spacer(1, 6))

        # =========================
        # 🖼️ IMAGES (S3-safe)
        # =========================
        if blog.images.exists():
            elements.append(Spacer(1, 10))

            for img in blog.images.all():
                try:
                    with img.image.open("rb") as img_file:
                        img_bytes = img_file.read()

                    img_buffer = BytesIO(img_bytes)

                    image = Image(img_buffer)

                    max_width = 400
                    image.drawWidth = max_width
                    image.drawHeight = max_width * (image.imageHeight / image.imageWidth)

                    elements.append(image)
                    elements.append(Spacer(1, 10))

                except Exception as e:
                    print("⚠️ Image load failed:", e)
                    continue

        elements.append(PageBreak())

    doc.build(elements)
    buffer.seek(0)

    filename = f"{user_name}_journals.pdf"

    return FileResponse(buffer, as_attachment=True, filename=filename)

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



def calculate_profile_completion(user_profile):
    personal_info = user_profile.personal_info or {}

    # =========================================
    # 🎯 ACTUAL FIELDS FROM YOUR FRONTEND
    # =========================================
    required_fields = [
        "age",
        "gender",
        "occupation",
        "relationship_status",
        "sleep_pattern",
        "physical_activity",
        "smoking",
        "alcohol",
        "mental_state",
    ]

    # =========================================
    # 🔍 COUNT FILLED FIELDS
    # =========================================
    filled_fields = 0

    for field in required_fields:
        value = personal_info.get(field)

        if value and str(value).strip().lower() not in ["", "null", "none"]:
            filled_fields += 1

    personal_score = filled_fields / len(required_fields)

    # =========================================
    # 📄 GOALSHEET
    # =========================================
    goalsheet_score = 1 if user_profile.goalsheet_file else 0

    # =========================================
    # 📊 FINAL SCORE
    # =========================================
    total_score = (personal_score + goalsheet_score) / 2
    percent = int(total_score * 100)

    return {
        "percent": percent,
        "is_complete": percent == 100,
        "missing": {
            "personal_info": personal_score < 1,
            "goalsheet": not bool(user_profile.goalsheet_file)
        }
    }


@login_required
def profile_completion_status(request):
    user_profile = request.user.profile
    data = calculate_profile_completion(user_profile)
    return JsonResponse(data)


@csrf_exempt
@login_required
def community_poll(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    choice = data.get("interested")  # True / False

    if choice is None:
        return JsonResponse({"error": "Invalid choice"}, status=400)

    user = request.user

    obj, created = CommunityInterest.objects.get_or_create(user=user)

    # 🔥 Allow update instead of blocking
    obj.is_interested = choice
    obj.save()

    return JsonResponse({
        "success": True,
        "updated": not created
    })


@login_required
def community_poll_stats(request):
    total = CommunityInterest.objects.count()
    interested = CommunityInterest.objects.filter(is_interested=True).count()

    return JsonResponse({
        "total_votes": total,
        "interested_votes": interested
    })

@login_required
def community_poll_status(request):
    try:
        obj = CommunityInterest.objects.get(user=request.user)
        return JsonResponse({
            "voted": True,
            "interested": obj.is_interested
        })
    except CommunityInterest.DoesNotExist:
        return JsonResponse({
            "voted": False
        })