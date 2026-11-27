import uuid

from django.contrib.auth import authenticate, get_user_model
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import SecurityEvent
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    SecurityEventCreateSerializer,
    UserMeSerializer,
)

User = get_user_model()


def issue_single_device_tokens(user, device_id: str = "", device_name: str = "") -> dict:
    """Bind the user to this device and rotate active_session_nonce so prior devices are revoked."""
    clean_device_id = (device_id or "").strip()[:128]
    clean_device_name = (device_name or "").strip()[:150]

    if (
        user.device_lock_enabled
        and not user.is_staff
        and user.active_device_id
        and clean_device_id
        and user.active_device_id != clean_device_id
    ):
        SecurityEvent.objects.create(
            user=user,
            event_type=SecurityEvent.EventType.DEVICE_SWITCH_BLOCKED,
            device_id=clean_device_id,
            device_name=clean_device_name,
            detail=f"Blocked login attempt; account locked to device {user.active_device_id}.",
        )
        raise PermissionDenied(
            detail="This subscription is locked to another device. Contact support to reset your device.",
            code="device_limit_reached",
        )

    if (
        user.active_device_id
        and clean_device_id
        and user.active_device_id != clean_device_id
    ):
        SecurityEvent.objects.create(
            user=user,
            event_type=SecurityEvent.EventType.SESSION_REPLACED,
            device_id=clean_device_id,
            device_name=clean_device_name,
            detail=f"Replaced active session from previous device {user.active_device_id}.",
        )

    nonce = uuid.uuid4().hex
    user.active_session_nonce = nonce
    if clean_device_id:
        user.active_device_id = clean_device_id
        user.active_device_name = clean_device_name
        user.device_bound_at = timezone.now()
    user.save(
        update_fields=[
            "active_session_nonce",
            "active_device_id",
            "active_device_name",
            "device_bound_at",
        ]
    )

    refresh = RefreshToken.for_user(user)
    refresh["sid"] = nonce
    refresh["did"] = user.active_device_id
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        device_id = request.data.get("device_id") or request.headers.get("X-Device-Id", "")
        device_name = request.data.get("device_name") or request.headers.get("X-Device-Name", "")
        tokens = issue_single_device_tokens(user, device_id=device_id, device_name=device_name)
        return Response(
            {
                "user": UserMeSerializer(user).data,
                **tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class SingleDeviceLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = authenticate(
            request=request,
            username=data["email"].strip().lower(),
            password=data["password"],
        )
        if not user or not user.is_active:
            return Response(
                {"detail": "No active account found with the given credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        device_id = data.get("device_id") or request.headers.get("X-Device-Id", "")
        device_name = data.get("device_name") or request.headers.get("X-Device-Name", "")
        tokens = issue_single_device_tokens(user, device_id=device_id, device_name=device_name)
        return Response(tokens)


class SingleDeviceRefreshView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_refresh = request.data.get("refresh")
        if not raw_refresh:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            refresh = RefreshToken(raw_refresh)
            user_id = refresh.get("user_id")
            token_sid = refresh.get("sid")
            user = User.objects.get(pk=user_id, is_active=True)
        except (TokenError, User.DoesNotExist):
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.active_session_nonce and token_sid != user.active_session_nonce:
            return Response(
                {
                    "detail": "Your account was signed in on another device. Only one active device is allowed.",
                    "code": "device_session_revoked",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        new_refresh = RefreshToken.for_user(user)
        new_refresh["sid"] = user.active_session_nonce
        new_refresh["did"] = user.active_device_id
        return Response(
            {
                "access": str(new_refresh.access_token),
                "refresh": str(new_refresh),
            }
        )


class LogoutView(APIView):
    def post(self, request):
        user = request.user
        user.active_session_nonce = uuid.uuid4().hex
        user.save(update_fields=["active_session_nonce"])
        return Response({"detail": "Signed out."})


class SecurityEventCreateView(APIView):
    def post(self, request):
        serializer = SecurityEventCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        SecurityEvent.objects.create(
            user=request.user,
            event_type=serializer.validated_data["event_type"],
            device_id=serializer.validated_data.get("device_id")
            or request.headers.get("X-Device-Id", ""),
            device_name=serializer.validated_data.get("device_name")
            or request.headers.get("X-Device-Name", ""),
            screen_name=serializer.validated_data.get("screen_name", ""),
            detail=serializer.validated_data.get("detail", ""),
        )
        return Response({"recorded": True}, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserMeSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return Response(
                {"detail": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Password updated successfully."})
