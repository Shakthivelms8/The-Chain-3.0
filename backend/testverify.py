import os
import django
from getpass import getpass
from django.contrib.auth.hashers import check_password

# 1️⃣ Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "the_chain.settings")  # replace with your settings module
django.setup()

# 2️⃣ Import your models
from accounts.models import CustomUser, UserProfile

# 3️⃣ Input from user
user_input = input("Enter your username or email: ").strip()
password_input = getpass("Enter your password: ")  # hides password input

# 4️⃣ Verification logic
try:
    user = CustomUser.objects.get(username=user_input)
except CustomUser.DoesNotExist:
    try:
        user = CustomUser.objects.get(email=user_input)
    except CustomUser.DoesNotExist:
        print("❌ Invalid username/email")
        exit()

if check_password(password_input, user.password):
    print("✅ Login successful!")
    try:
        profile = UserProfile.objects.get(user=user)
        print("User Info:")
        print(f"  ID: {user.id}")
        print(f"  Username: {user.username}")
        print(f"  Email: {user.email}")
        print(f"  Full Name: {profile.full_name}")
        print(f"  Phone: {profile.phone_number}")
    except UserProfile.DoesNotExist:
        print("⚠️ Profile not found for this user")
else:
    print("❌ Invalid password")
