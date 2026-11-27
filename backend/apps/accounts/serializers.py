from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.taxonomy.models import Exam
from .models import SecurityEvent, UserProfile

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    primary_exam_id = serializers.PrimaryKeyRelatedField(
        source="primary_exam",
        queryset=Exam.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    target_exam_ids = serializers.PrimaryKeyRelatedField(
        source="target_exams",
        queryset=Exam.objects.filter(is_active=True),
        many=True,
        required=False,
    )

    class Meta:
        model = UserProfile
        fields = ("primary_exam_id", "target_exam_ids", "theme_preference", "updated_at")
        read_only_fields = ("updated_at",)


class UserMeSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "is_staff", "date_joined", "profile")
        read_only_fields = ("id", "email", "is_staff", "date_joined")

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)
        if "full_name" in validated_data:
            instance.full_name = validated_data["full_name"]
            instance.save(update_fields=["full_name"])

        if profile_data is not None:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            target_exams = profile_data.pop("target_exams", None)
            for attr, val in profile_data.items():
                setattr(profile, attr, val)
            profile.save()
            if target_exams is not None:
                profile.target_exams.set(target_exams)

        return instance


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "password")
        read_only_fields = ("id",)

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data.get("full_name", ""),
        )


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    device_id = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    device_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")


class SecurityEventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SecurityEvent
        fields = ("event_type", "device_id", "device_name", "screen_name", "detail")

    def validate_event_type(self, value):
        if value != SecurityEvent.EventType.SCREENSHOT_ATTEMPT:
            raise serializers.ValidationError("Unsupported client security event type.")
        return value
