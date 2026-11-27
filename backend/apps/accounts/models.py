import uuid
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    # Single-device & subscription anti-sharing fields
    active_device_id = models.CharField(max_length=128, blank=True, default="")
    active_device_name = models.CharField(max_length=150, blank=True, default="")
    active_session_nonce = models.CharField(max_length=64, blank=True, default="")
    device_bound_at = models.DateTimeField(null=True, blank=True)
    device_lock_enabled = models.BooleanField(
        default=False,
        help_text="When enabled, blocks logins from any device other than active_device_id until reset by an admin.",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email


class UserProfile(models.Model):
    class ThemePreference(models.TextChoices):
        LIGHT = "LIGHT", "Light"
        DARK = "DARK", "Dark"
        SYSTEM = "SYSTEM", "System"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile"
    )
    primary_exam = models.ForeignKey(
        "taxonomy.Exam",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="primary_users",
    )
    target_exams = models.ManyToManyField(
        "taxonomy.Exam", blank=True, related_name="targeting_users"
    )
    theme_preference = models.CharField(
        max_length=10,
        choices=ThemePreference.choices,
        default=ThemePreference.SYSTEM,
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.email})"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


class SecurityEvent(models.Model):
    class EventType(models.TextChoices):
        SCREENSHOT_ATTEMPT = "SCREENSHOT_ATTEMPT", "Screenshot Attempt"
        DEVICE_SWITCH_BLOCKED = "DEVICE_SWITCH_BLOCKED", "Device Switch Blocked"
        SESSION_REPLACED = "SESSION_REPLACED", "Previous Device Session Replaced"
        DEVICE_RESET = "DEVICE_RESET", "Admin Device Reset"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="security_events"
    )
    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True)
    device_id = models.CharField(max_length=128, blank=True, default="")
    device_name = models.CharField(max_length=150, blank=True, default="")
    screen_name = models.CharField(max_length=120, blank=True, default="")
    detail = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} · {self.event_type} ({self.created_at:%Y-%m-%d %H:%M})"
