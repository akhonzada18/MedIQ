import uuid

from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SecurityEvent, User


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "is_staff",
            "is_active",
            "device_lock_enabled",
            "active_device_id",
            "active_device_name",
            "device_bound_at",
            "date_joined",
        )
        read_only_fields = (
            "id",
            "email",
            "active_device_id",
            "active_device_name",
            "device_bound_at",
            "date_joined",
        )


class AdminSecurityEventSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = SecurityEvent
        fields = (
            "id",
            "user_email",
            "event_type",
            "device_id",
            "device_name",
            "screen_name",
            "detail",
            "created_at",
        )


class AdminUserListView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = User.objects.all()[:100]
        return Response(AdminUserSerializer(qs, many=True).data)


class AdminUserDetailView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        ser = AdminUserSerializer(user, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class AdminUserResetDeviceView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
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
            detail=f"Device reset via Web Admin Portal by {request.user.email}.",
        )
        return Response(AdminUserSerializer(user).data)


class AdminSecurityEventListView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = SecurityEvent.objects.select_related("user")[:100]
        return Response(AdminSecurityEventSerializer(qs, many=True).data)


urlpatterns = [
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("users/<uuid:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("users/<uuid:pk>/reset-device/", AdminUserResetDeviceView.as_view(), name="admin-user-reset-device"),
    path("security-events/", AdminSecurityEventListView.as_view(), name="admin-security-events"),
]
