from django.urls import path

from .views import (
    ChangePasswordView,
    LogoutView,
    MeView,
    RegisterView,
    SecurityEventCreateView,
    SingleDeviceLoginView,
    SingleDeviceRefreshView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", SingleDeviceLoginView.as_view(), name="auth-login"),
    path("auth/refresh/", SingleDeviceRefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("security/events/", SecurityEventCreateView.as_view(), name="security-events"),
    path("me/", MeView.as_view(), name="user-me"),
    path("me/change-password/", ChangePasswordView.as_view(), name="user-change-password"),
]
