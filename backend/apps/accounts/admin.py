import uuid

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import SecurityEvent, User, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    filter_horizontal = ("target_exams",)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "email",
        "full_name",
        "device_lock_enabled",
        "active_device_name",
        "is_staff",
        "is_active",
        "date_joined",
    )
    list_filter = ("device_lock_enabled", "is_staff", "is_active")
    search_fields = ("email", "full_name", "active_device_id", "active_device_name")
    ordering = ("-date_joined",)
    inlines = (UserProfileInline,)
    actions = ["reset_bound_device"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("full_name",)}),
        (
            "Device & Subscription Security",
            {
                "fields": (
                    "device_lock_enabled",
                    "active_device_id",
                    "active_device_name",
                    "device_bound_at",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "password1", "password2", "is_staff"),
            },
        ),
    )

    @admin.action(description="Reset bound device & force sign-out")
    def reset_bound_device(self, request, queryset):
        count = 0
        for user in queryset:
            user.active_device_id = ""
            user.active_device_name = ""
            user.device_bound_at = None
            user.active_session_nonce = uuid.uuid4().hex
            user.save(
                update_fields=[
                    "active_device_id",
                    "active_device_name",
                    "device_bound_at",
                    "active_session_nonce",
                ]
            )
            SecurityEvent.objects.create(
                user=user,
                event_type=SecurityEvent.EventType.DEVICE_RESET,
                detail=f"Device binding reset by admin {request.user.email}.",
            )
            count += 1
        self.message_user(request, f"Reset bound device for {count} user(s).")


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ("user", "event_type", "device_name", "screen_name", "created_at")
    list_filter = ("event_type", "created_at")
    search_fields = ("user__email", "device_id", "device_name", "detail")
    readonly_fields = (
        "user",
        "event_type",
        "device_id",
        "device_name",
        "screen_name",
        "detail",
        "created_at",
    )
