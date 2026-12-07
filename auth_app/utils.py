"""Helper functions of the auth app."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


def build_activation_url(user):
    """Build the activation URL for the given user."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    path = "pages/auth/activate.html"
    return f"{settings.FRONTEND_URL}/{path}?uid={uid}&token={token}"


def send_activation_email(user):
    """Send the activation email with HTML and text version."""
    url = build_activation_url(user)
    html = render_to_string(
        "emails/activation_email.html",
        {"activation_link": url, "user_email": user.email},
    )
    email = EmailMultiAlternatives(
        subject="Confirm your email",
        body=f"Activate your account: {url}",
        to=[user.email],
    )
    email.attach_alternative(html, "text/html")
    email.send()


def get_user_from_uid(uidb64):
    """Decode the uid from the link and return the user or None."""
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return User.objects.get(pk=user_id)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None


def activate_user(uidb64, token):
    """Activate the user if uid and token are valid."""
    user = get_user_from_uid(uidb64)
    if user is None or not default_token_generator.check_token(user, token):
        return False
    user.is_active = True
    user.save(update_fields=["is_active"])
    return True


def set_auth_cookie(response, name, value, max_age):
    """Set one JWT as a secure HttpOnly cookie."""
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
    )


def set_login_cookies(response, user):
    """Create access and refresh token and set both as cookies."""
    refresh = RefreshToken.for_user(user)
    lifetimes = settings.SIMPLE_JWT
    set_auth_cookie(
        response, "access_token", str(refresh.access_token),
        int(lifetimes["ACCESS_TOKEN_LIFETIME"].total_seconds()),
    )
    set_auth_cookie(
        response, "refresh_token", str(refresh),
        int(lifetimes["REFRESH_TOKEN_LIFETIME"].total_seconds()),
    )


def blacklist_refresh_token(raw_token):
    """Put the refresh token on the blacklist, ignore invalid tokens."""
    try:
        RefreshToken(raw_token).blacklist()
    except TokenError:
        pass


def delete_login_cookies(response):
    """Remove both JWT cookies from the browser."""
    response.delete_cookie("access_token", samesite="Lax")
    response.delete_cookie("refresh_token", samesite="Lax")


def refresh_access_token(raw_token):
    """Return a new access token, or None if the refresh token is invalid."""
    try:
        return str(RefreshToken(raw_token).access_token)
    except TokenError:
        return None


def set_access_cookie(response, access_token):
    """Set only the access token cookie (used by the token refresh)."""
    lifetime = settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"]
    set_auth_cookie(
        response, "access_token", access_token,
        int(lifetime.total_seconds()),
    )