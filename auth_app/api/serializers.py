"""Serializers for register, login, password reset and confirm."""

from django.contrib.auth import get_user_model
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