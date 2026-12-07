"""Views of the auth app."""

from django.contrib.auth.tokens import default_token_generator
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_app.utils import (
    activate_user,
    blacklist_refresh_token,
    delete_login_cookies,
    refresh_access_token,
    request_password_reset,
    reset_password,
    send_activation_email,
    set_access_cookie,
    set_login_cookies,
)

from .serializers import (
    LoginSerializer,
    PasswordConfirmSerializer,
    PasswordResetSerializer,
    RegistrationSerializer,
)

LOGOUT_MESSAGE = (
    "Logout successful! All tokens will be deleted. "
    "Refresh token is now invalid."
)


class RegisterView(APIView):
    """Register a new inactive user and send the activation email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Validate the data, create the user and return 201."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_activation_email(user)
        return Response(
            {
                "user": {"id": user.id, "email": user.email},
                "token": default_token_generator.make_token(user),
            },
            status=status.HTTP_201_CREATED,
        )


class ActivateView(APIView):
    """Activate a user account with uid and token from the email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        """Return 200 when the account was activated, otherwise 400."""
        if activate_user(uidb64, token):
            return Response({"message": "Account successfully activated."})
        return Response(
            {"message": "Activation failed."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class LoginView(APIView):
    """Log in an active user and set the JWT cookies."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Check the credentials and return the user data."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        response = Response({
            "detail": "Login successful",
            "user": {"id": user.id, "username": user.email},
        })
        set_login_cookies(response, user)
        return response


class LogoutView(APIView):
    """Log out the user by blacklisting the refresh token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Blacklist the refresh cookie and delete both cookies."""
        raw_token = request.COOKIES.get("refresh_token")
        if raw_token is None:
            return Response(
                {"detail": "Refresh token is missing."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        blacklist_refresh_token(raw_token)
        response = Response({"detail": LOGOUT_MESSAGE})
        delete_login_cookies(response)
        return response


class TokenRefreshView(APIView):
    """Create a new access token cookie from the refresh token cookie."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Return 200 with a new access cookie, 400 or 401 on errors."""
        raw_token = request.COOKIES.get("refresh_token")
        if raw_token is None:
            return Response(
                {"detail": "Refresh token is missing."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        access_token = refresh_access_token(raw_token)
        if access_token is None:
            return Response(
                {"detail": "Invalid refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        response = Response({"detail": "Token refreshed"})
        set_access_cookie(response, access_token)
        return response


class PasswordResetView(APIView):
    """Send a password reset email without revealing if the user exists."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Always return 200, the email is only sent to active users."""
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data["email"])
        return Response(
            {"detail": "An email has been sent to reset your password."}
        )


class PasswordConfirmView(APIView):
    """Set a new password with uid and token from the reset email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, uidb64, token):
        """Return 200 when the password was changed, otherwise 400."""
        serializer = PasswordConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_password = serializer.validated_data["new_password"]
        if reset_password(uidb64, token, new_password):
            return Response(
                {"detail": "Your Password has been successfully reset."}
            )
        return Response(
            {"detail": "Password reset failed."},
            status=status.HTTP_400_BAD_REQUEST,
        )
