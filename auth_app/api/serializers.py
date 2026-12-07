"""Serializers for register, login, password reset and confirm."""

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegistrationSerializer(serializers.Serializer):
    """Validate registration data and create an inactive user."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirmed_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Check that the passwords match and the email is not used yet."""
        if attrs["password"] != attrs["confirmed_password"]:
            raise serializers.ValidationError("Please check your input.")
        validate_password(attrs["password"])
        if User.objects.filter(email__iexact=attrs["email"]).exists():
            raise serializers.ValidationError("Please check your input.")
        return attrs

    def create(self, validated_data):
        """Create the user, inactive until the email is confirmed."""
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
        )


class LoginSerializer(serializers.Serializer):
    """Check email and password of an active user."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate the user with a generic error message."""
        user = authenticate(email=attrs["email"], password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Please check your input.")
        attrs["user"] = user
        return attrs


class PasswordResetSerializer(serializers.Serializer):
    """Validate the email for a password reset request."""

    email = serializers.EmailField()


class PasswordConfirmSerializer(serializers.Serializer):
    """Validate the new password and its confirmation."""

    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Check that both passwords match and are strong enough."""
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError("Please check your input.")
        validate_password(attrs["new_password"])
        return attrs
