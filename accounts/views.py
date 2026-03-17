"""
API Views for authentication.

Authentication: "Who are you?"
- Signup
- Login (JWT)
- Email verification
- Password reset
"""

import logging
import random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import (
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    EmailVerificationSerializer,
    LogoutSerializer,
    ResendPasswordSerializer,
    ResendVerificationSerializer,
    SignupSerializer,
    StandardResponseSerializer,
    UserSerializer,
)
from .tasks import (
    send_password_change_otp,
    send_verification_email,
    send_welcome_email,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class AuthViewSet(GenericViewSet):
    """
    ViewSet for authentication operations.
    """

    def get_permissions(self):
        if self.action in [
            "signup",
            "login",
            "verify_email",
            "resend_verification",
            "resend_password",
        ]:
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "signup":
            return SignupSerializer
        elif self.action == "login":
            return CustomTokenObtainPairSerializer
        elif self.action == "logout":
            return LogoutSerializer
        elif self.action == "verify_email":
            return EmailVerificationSerializer
        elif self.action == "change_password":
            return ChangePasswordSerializer
        elif self.action in ["profile", "update_profile"]:
            return UserSerializer
        return UserSerializer

    @extend_schema(tags=["Auth - Signup"])
    @action(detail=False, methods=["post"])
    def signup(self, request):
        """
        User registration endpoint.

        POST /api/auth/signup/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate and store OTP in Redis
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        cache_key = f"email_otp_{user.id}"
        cache.set(cache_key, otp, timeout=settings.OTP_EXPIRE_SECONDS)

        # Log OTP for local testing (also plain OTP to ensure visibility)
        logger.info(f"[OTP-API] Generated OTP for {user.email}: {otp}")
        print(f"OTP_API:{otp}")

        # Send verification email asynchronously
        send_verification_email.delay(user.id, otp)  # type: ignore

        return StandardResponseSerializer.response(
            message="Account created successfully. Please verify your email.",
            data={"user": UserSerializer(user).data},
            status_code=status.HTTP_201_CREATED,
        )

    @extend_schema(tags=["Auth - Login"])
    @action(detail=False, methods=["post"])
    def login(self, request):
        """
        JWT Login endpoint.

        POST /api/auth/login/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return StandardResponseSerializer.response(
            message="Login successful.",
            data=serializer.validated_data,
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth - Login"],
        request=LogoutSerializer,
        responses={200: OpenApiResponse(description="Successfully logged out")},
    )
    @action(detail=False, methods=["post"])
    def logout(self, request):
        """
        Logout endpoint - blacklists the refresh token.

        POST /api/auth/logout/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            refresh_token = serializer.validated_data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()

            return StandardResponseSerializer.response(
                message="Successfully logged out", status_code=status.HTTP_200_OK
            )
        except Exception:
            return StandardResponseSerializer.response(
                message="Invalid token", status_code=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        tags=["Auth - Email Verification"],
        request=EmailVerificationSerializer,
        responses={200: OpenApiResponse(description="Email verified successfully")},
    )
    @action(detail=False, methods=["post"], url_path="verify-email")
    def verify_email(self, request):
        """
        Email verification endpoint.

        POST /api/auth/verify-email/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Support both authenticated users and unauthenticated verification
        code = serializer.validated_data["code"]
        email = serializer.validated_data.get("email")

        if request.user and getattr(request.user, "is_authenticated", False):
            user = request.user
        else:
            if not email:
                return StandardResponseSerializer.response(
                    message="Email must be provided for unauthenticated verification.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                return StandardResponseSerializer.response(
                    message="User with this email does not exist.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )

        cache_key = f"email_otp_{user.id}"
        stored_otp = cache.get(cache_key)

        if not stored_otp:
            return StandardResponseSerializer.response(
                message="OTP has expired. Please request a new one.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if code != stored_otp:
            return StandardResponseSerializer.response(
                message="Invalid OTP code.", status_code=status.HTTP_400_BAD_REQUEST
            )

        user.is_email_verified = True
        # Ensure the flag is persisted correctly
        user.save(update_fields=["is_email_verified"])
        cache.delete(cache_key)

        send_welcome_email.delay(user.id)  # type: ignore
        # Issue JWT tokens on successful verification
        refresh = RefreshToken.for_user(user)
        tokens = {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }

        return StandardResponseSerializer.response(
            message="Email verified successfully.",
            data={"user": UserSerializer(user).data, "tokens": tokens},
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth - Email Verification"],
        request=EmailVerificationSerializer,
        responses={200: OpenApiResponse(description="Password OTP verified")},
    )
    @action(detail=False, methods=["post"], url_path="verify-password")
    def verify_password(self, request):
        """
        Verify OTP sent for password verification (authenticated flow).

        POST /api/auth/verify-password/
        Payload: {"code": "123456"}
        """
        serializer = EmailVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"]

        if not request.user or not getattr(request.user, "is_authenticated", False):
            return StandardResponseSerializer.response(
                message="Authentication required to verify password OTP.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = request.user
        cache_key = f"password_otp_{user.id}"
        stored_otp = cache.get(cache_key)

        if not stored_otp:
            return StandardResponseSerializer.response(
                message="OTP has expired. Please request a new one.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if code != stored_otp:
            return StandardResponseSerializer.response(
                message="Invalid OTP code.", status_code=status.HTTP_400_BAD_REQUEST
            )

        # Mark that the user has verified OTP for password change (short-lived)
        cache.delete(cache_key)
        # If there's a pending password, apply it now
        pending_key = f"password_pending_{user.id}"
        pending_password = cache.get(pending_key)
        if pending_password:
            user.set_password(pending_password)
            user.save(update_fields=["password"])
            cache.delete(pending_key)
            return StandardResponseSerializer.response(
                message="Password OTP verified and password changed successfully.",
                status_code=status.HTTP_200_OK,
            )

        # Otherwise just mark verification flag briefly (compat)
        cache.set(
            f"password_verified_{user.id}",
            True,
            timeout=getattr(settings, "OTP_EXPIRE_SECONDS", 300),
        )

        return StandardResponseSerializer.response(
            message="Password OTP verified successfully.",
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth - Email Verification"],
        request=ResendVerificationSerializer,
        responses={
            200: OpenApiResponse(description="Verification code sent to your email.")
        },
    )
    @action(
        detail=False,
        methods=["post"],
        url_path="resend-verification",
        permission_classes=[AllowAny],
    )
    def resend_verification(self, request):
        """
        Resend verification OTP.
        POST /api/auth/resend-verification/
        Payload: {"email": "user@example.com"}
        """
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return StandardResponseSerializer.response(
                message="User with this email does not exist.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if user.is_email_verified:
            return StandardResponseSerializer.response(
                message="Email is already verified.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        cache_key = f"email_otp_{user.id}"
        cache.set(cache_key, otp, timeout=settings.OTP_EXPIRE_SECONDS)
        # Log OTP for local testing (also plain OTP for visibility)
        logger.info(f"[OTP-API] Resend OTP for {user.email}: {otp}")
        print(f"OTP_API:{otp}")
        send_verification_email.delay(user.id, otp)  # type: ignore
        return StandardResponseSerializer.response(
            message="Verification code sent to your email.",
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth - Password"],
        request=ResendPasswordSerializer,
        responses={
            200: OpenApiResponse(description="Password OTP sent if user is verified")
        },
    )
    @action(detail=False, methods=["post"], url_path="resend-password")
    def resend_password(self, request):
        """
        Resend password flow.

        - mode=email_reset (unauthenticated): requires `email` -> sends password reset link/token
        - mode=password_verification (authenticated): sends OTP for password verification to current user
        """
        serializer = ResendPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return StandardResponseSerializer.response(
                message="User with this email does not exist.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if not user.is_email_verified:
            return StandardResponseSerializer.response(
                message="Email is not verified. Cannot send password OTP.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Send OTP for password change to the user's email
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        cache_key = f"password_otp_{user.id}"
        cache.set(cache_key, otp, timeout=settings.OTP_EXPIRE_SECONDS)
        # do not expose OTP in production logs, kept here for dev/debug
        logger.info(f"[PASSWORD-OTP] OTP for {user.email}: {otp}")
        print(f"PASSWORD_OTP:{otp}")
        send_password_change_otp.delay(user.id, otp)  # type: ignore
        return StandardResponseSerializer.response(
            message="Password verification OTP sent to the provided email (if verified).",
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(tags=["Auth - Profile"])
    @action(detail=False, methods=["get"])
    def profile(self, request):
        """
        Get current user's profile.

        GET /api/auth/profile/
        """
        serializer = self.get_serializer(request.user)
        return StandardResponseSerializer.response(
            message="Profile retrieved successfully.",
            data={"user": serializer.data},
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(tags=["Auth - Profile"])
    @action(detail=False, methods=["put", "patch"], url_path="profile/update")
    def update_profile(self, request):
        """
        Update current user's profile.

        PUT /api/auth/profile/update/
        """
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return StandardResponseSerializer.response(
            message="Profile updated successfully.",
            data={"user": serializer.data},
            status_code=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth - Profile"],
        request=ChangePasswordSerializer,
        responses={200: OpenApiResponse(description="Password changed successfully")},
    )
    @action(detail=False, methods=["post"], url_path="change-password")
    def change_password(self, request):
        """
        Change password endpoint.

        POST /api/auth/change-password/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if not user or not getattr(user, "is_authenticated", False):
            return StandardResponseSerializer.response(
                message="Authentication required to change password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        # Generate OTP and cache the new password until OTP verification
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        cache_key = f"password_otp_{user.id}"
        cache.set(cache_key, otp, timeout=settings.OTP_EXPIRE_SECONDS)

        # Cache the pending new password (short-lived)
        pending_key = f"password_pending_{user.id}"
        cache.set(
            pending_key,
            serializer.validated_data["new_password"],
            timeout=settings.OTP_EXPIRE_SECONDS,
        )

        logger.info(
            f"[PASSWORD-CHANGE] Pending password set for {user.email}, OTP: {otp}"
        )
        print(f"PASSWORD_CHANGE_OTP:{otp}")

        # Send OTP email using password change template
        send_password_change_otp.delay(user.id, otp)  # type: ignore

        return StandardResponseSerializer.response(
            message="OTP sent to your email. Please verify to complete the password change.",
            status_code=status.HTTP_200_OK,
        )


# Keep TokenObtainPairView for token refresh (SimpleJWT's built-in)
class LoginView(TokenObtainPairView):
    """Alternative login using SimpleJWT's TokenObtainPairView."""

    serializer_class = CustomTokenObtainPairSerializer
