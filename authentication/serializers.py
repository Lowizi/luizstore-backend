"""
Serializers for User authentication and profile (moved from accounts).
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class StandardResponseSerializer(serializers.Serializer):
    """
    Standard API response wrapper serializer.
    """

    status = serializers.IntegerField()
    message = serializers.CharField()
    data = serializers.DictField(required=False, allow_null=True)

    @classmethod
    def response(cls, message: str, data=None, status_code: int = 200):
        from rest_framework.response import Response

        response_data = {
            "status": status_code,
            "message": message,
        }
        if data is not None:
            response_data["data"] = data

        return Response(response_data, status=status_code)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_email_verified",
            "is_seller_approved",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "date_joined",
            "is_seller_approved",
            "role",
            "is_email_verified",
        ]


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )
    password_confirm = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "password_confirm",
            "first_name",
            "last_name",
            "role",
        ]

    def validate_role(self, value):
        if value not in ["buyer", "seller"]:
            raise serializers.ValidationError(
                'Role must be either "buyer" or "seller".'
            )
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        user = User.objects.create_user(**validated_data)
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        user: User = self.user  # type: ignore[assignment]
        return {
            "access": data["access"],
            "refresh": data["refresh"],
            "user": {
                "id": getattr(user, "id", None),
                "email": getattr(user, "email", ""),
                "first_name": getattr(user, "first_name", ""),
                "last_name": getattr(user, "last_name", ""),
                "role": getattr(user, "role", ""),
                "is_email_verified": getattr(user, "is_email_verified", False),
            },
        }


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )
    new_password_confirm = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "New passwords do not match."}
            )
        return attrs


class EmailVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    code = serializers.CharField(required=True, min_length=6, max_length=6)

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Code must be 6 digits.")
        return value

    def validate(self, attrs):
        if "email" not in attrs or not attrs.get("email"):
            return attrs
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True, help_text="JWT refresh token to blacklist")


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResendPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
