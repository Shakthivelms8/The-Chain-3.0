from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils import timezone


# -----------------------------------------
# 📂 DYNAMIC UPLOAD PATHS (S3 CLEAN STRUCTURE)
# -----------------------------------------
def profile_pic_path(instance, filename):
    return f"profile_pics/{instance.user.id}/{filename}"


def goalsheet_path(instance, filename):
    return f"goalsheets/{instance.user.id}/{filename}"


def blog_file_path(instance, filename):
    return f"blogs/{instance.user.user.id}/{filename}"


def journal_image_path(instance, filename):
    return f"journal_images/{instance.blog.user.user.id}/{filename}"


def library_file_path(instance, filename):
    return f"library/{instance.user.user.id}/{filename}"


# -----------------------------------------
# 👤 CUSTOM USER
# -----------------------------------------
class CustomUser(AbstractUser):

    groups = models.ManyToManyField(
        Group,
        related_name="customuser_set",
        blank=True,
        help_text="The groups this user belongs to.",
        verbose_name="groups",
    )

    user_permissions = models.ManyToManyField(
        Permission,
        related_name="customuser_set",
        blank=True,
        help_text="Specific permissions for this user.",
        verbose_name="user permissions",
    )

    def __str__(self):
        return self.username


# -----------------------------------------
# 👤 USER PROFILE
# -----------------------------------------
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
    address = models.TextField(null=True, blank=True)

    profile_picture = models.ImageField(upload_to=profile_pic_path, blank=True, null=True)
    goalsheet_file = models.FileField(upload_to=goalsheet_path, blank=True, null=True)

    personal_info = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.full_name} ({self.username})"


# -----------------------------------------
# 📓 BLOG
# -----------------------------------------
class Blog(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="blogs")
    title = models.CharField(max_length=255, blank=True, null=True)

    content_file = models.FileField(upload_to=blog_file_path)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Blog by {self.user.username} at {self.created_at}"


# -----------------------------------------
# 🖼️ JOURNAL IMAGES
# -----------------------------------------
class JournalImage(models.Model):
    blog = models.ForeignKey(
        Blog,
        on_delete=models.CASCADE,
        related_name="images"
    )

    image = models.ImageField(upload_to=journal_image_path)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.blog.title or self.blog.id}"


# -----------------------------------------
# 📚 LIBRARY
# -----------------------------------------
class Library(models.Model):
    user = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name="library")

    library_file = models.FileField(upload_to=library_file_path, blank=True, null=True)

    books_json = models.JSONField(null=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Library ({self.user.username})"


# -----------------------------------------
# 📊 REPORTS (UNCHANGED - SAFE)
# -----------------------------------------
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

    report_type = models.CharField(max_length=10, choices=REPORT_TYPE_CHOICES)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="draft"
    )

    # ⚠️ Keeping this unchanged to avoid breaking your system
    file_path = models.CharField(max_length=500)

    created_at = models.DateTimeField(auto_now_add=True)

    reference_date = models.DateField()

    emotion_summary = models.CharField(max_length=100, blank=True, null=True)
    energy_level = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.report_type} - {self.reference_date} ({self.status})"


# -----------------------------------------
# 🔐 OTP
# -----------------------------------------
class OTP(models.Model):
    email = models.EmailField(db_index=True)
    otp = models.CharField(max_length=6)
    purpose = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"{self.email} | {self.purpose}"


class CommunityInterest(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="community_interest"
    )
    is_interested = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class DailyAIUsage(models.Model):
    user = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name="daily_ai_usage"
    )

    date = models.DateField(default=timezone.localdate)

    rephrase_count = models.PositiveIntegerField(default=0)
    goalsheet_count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('user', 'date')
        indexes = [
            models.Index(fields=['user', 'date']),  # 🔥 performance boost
        ]

    def __str__(self):
        return (
            f"{self.user.username} | {self.date} | "
            f"Rephrase: {self.rephrase_count}, Goalsheet: {self.goalsheet_count}"
        )