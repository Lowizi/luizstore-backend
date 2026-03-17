"""
Serializers for User authentication and profile.

Serializers handle:
- Data validation
- Data transformation (Python <-> JSON)
- Password hashing on signup
"""

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class StandardResponseSerializer(serializers.Serializer):
    """
    Standard API response wrapper serializer.
    
    All API responses follow this format:
    {
        "status": 200,
        "message": "Success message",
        "data": {...}  // optional
    }
    
    Usage:
        return StandardResponseSerializer.response(
            message="Success",
            data=UserSerializer(user).data,
            status_code=200
        )
    """
    
    status = serializers.IntegerField()
    message = serializers.CharField()
    data = serializers.DictField(required=False, allow_null=True)
    
    @classmethod
    def response(cls, message: str, data=None, status_code: int = 200):
        """
        Create a standardized Response object.
        
        Args:
            message: Response message
            data: Optional data payload (dict, serializer.data, or None)
            status_code: HTTP status code
            
        Returns:
            DRF Response object with standardized format
        """
        from rest_framework.response import Response
        
        response_data = {
            'status': status_code,
            'message': message,
        }
        if data is not None:
            response_data['data'] = data
        
        return Response(response_data, status=status_code)


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model.
    Used for returning user data in responses.
    """
    
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'role',
            'is_email_verified',
            'is_seller_approved',
            'date_joined',
        ]
        # Users should not be able to modify their role or email verification status
        read_only_fields = ['id', 'date_joined', 'is_seller_approved', 'role', 'is_email_verified']


class SignupSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.
    
    Validates:
    - Email uniqueness
    - Password strength
    - Role is buyer or seller (admin created manually)
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'email',
            'password',
            'password_confirm',
            'first_name',
            'last_name',
            'role',
        ]
    
    def validate_role(self, value):
        """Ensure only buyer or seller can sign up (no admin signup)."""
        if value not in ['buyer', 'seller']:
            raise serializers.ValidationError(
                'Role must be either "buyer" or "seller".'
            )
        return value
    
    def validate(self, attrs):
        """Validate that passwords match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs
    
    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer.
    
    Returns standard API response format:
    {
        "status": 200,
        "message": "Login successful",
        "data": {
            "access": "...",
            "refresh": "...",
            "user": {...}
        }
    }
    """
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Cast to our User model for type checking
        user: User = self.user  # type: ignore[assignment]
        
        # Return tokens and user payload (view will wrap into standard response)
        return {
            'access': data['access'],
            'refresh': data['refresh'],
            'user': {
                'id': getattr(user, 'id', None),
                'email': getattr(user, 'email', ''),
                'first_name': getattr(user, 'first_name', ''),
                'last_name': getattr(user, 'last_name', ''),
                'role': getattr(user, 'role', ''),
                'is_email_verified': getattr(user, 'is_email_verified', False),
            }
        }


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for password change.
    """
    
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'New passwords do not match.'
            })
        return attrs


class EmailVerificationSerializer(serializers.Serializer):
    """
    Serializer for email verification OTP.
    """
    email = serializers.EmailField(required=False)
    code = serializers.CharField(
        required=True,
        min_length=6,
        max_length=6
    )
    
    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError('Code must be 6 digits.')
        return value

    def validate(self, attrs):
        # If user is unauthenticated, email must be provided
        if 'email' not in attrs or not attrs.get('email'):
            return attrs
        return attrs


class LogoutSerializer(serializers.Serializer):
    """
    Serializer for logout request.
    """
    
    refresh = serializers.CharField(
        required=True,
        help_text='JWT refresh token to blacklist'
    )

class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResendPasswordSerializer(serializers.Serializer):
    """
    Serializer for resend-password endpoint.

    Accepts only `email` and is used to send a password-change OTP
    to an already verified user.
    """
    email = serializers.EmailField()
