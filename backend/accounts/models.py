from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils import timezone

# Custom User model to replace UserCredentials and GoogleUser common fields
class CustomUser(AbstractUser):
    # Add any extra fields you want
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    # Fix the reverse accessor clash
    groups = models.ManyToManyField(
        Group,
        related_name="customuser_set",  # <-- change this to avoid clash
        blank=True,
        help_text="The groups this user belongs to.",
        verbose_name="groups",
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name="customuser_set",  # <-- change this to avoid clash
        blank=True,
        help_text="Specific permissions for this user.",
        verbose_name="user permissions",
    )

    def __str__(self):
        return self.username





# User Profile model
class UserProfile(models.Model):
    USER_TYPE_CHOICES = [
        ('credentials', 'UserCredentials'),
        ('google', 'Google'),
    ]

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES)
    full_name = models.CharField(max_length=255)
    username = models.CharField(max_length=150)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    goalsheet_file = models.FileField(upload_to='goalsheet/', blank=True, null=True)
    personal_info = models.JSONField(default=dict, blank=True)




    def __str__(self):
        return f"{self.full_name} ({self.username})"
    

class Blog(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="blogs")
    title = models.CharField(max_length=255, blank=True, null=True)
    content_file = models.FileField(upload_to="blogs/")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Blog by {self.user.username} at {self.created_at}"
    


class JournalImage(models.Model):
    blog = models.ForeignKey(
        Blog,
        on_delete=models.CASCADE,
        related_name="images"
    )
    image = models.ImageField(upload_to="journal_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.blog.title or self.blog.id}"

class Library(models.Model):
    user = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name="library")
    library_file = models.FileField(upload_to="library/", blank=True, null=True)
    books_json = models.JSONField(null=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Library ({self.user.username})"



class Report(models.Model):

    REPORT_TYPE_CHOICES = [
        ("daily", "Daily"),
        ("weekly", "Weekly"),
        ("monthly", "Monthly"),
        ("yearly", "Yearly"),
    ]

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("final", "Final"),
    ]

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="reports"
    )

    report_type = models.CharField(
        max_length=10,
        choices=REPORT_TYPE_CHOICES
    )

    # 🔥 NEW: draft vs final (important for your logic)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="draft"
    )

    file_path = models.CharField(max_length=500)

    created_at = models.DateTimeField(auto_now_add=True)

    reference_date = models.DateField()  # 🔥 core identifier (day/week/month)

    # optional structured insights (future analytics)
    emotion_summary = models.CharField(max_length=100, blank=True, null=True)
    energy_level = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.report_type} - {self.reference_date} ({self.status})"



class OTP(models.Model):
    email = models.EmailField(db_index=True)
    otp = models.CharField(max_length=6)
    purpose = models.CharField(max_length=50)  # register, forgot_password, etc.

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"{self.email} | {self.purpose}"