from rest_framework import exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication


class SingleDeviceJWTAuthentication(JWTAuthentication):
    """Rejects tokens whose session nonce (sid) no longer matches the user's active session.

    Ensures only one device can stay authenticated per account at any time.
    """

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        token_sid = validated_token.get("sid")
        if user.active_session_nonce and token_sid != user.active_session_nonce:
            raise exceptions.AuthenticationFailed(
                detail={
                    "detail": "Your account was signed in on another device. Only one active device is allowed.",
                    "code": "device_session_revoked",
                },
                code="device_session_revoked",
            )
        return user
