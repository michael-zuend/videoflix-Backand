"""Helper functions of the auth app."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.html import strip_tags
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


def build_frontend_url(user, page):
    """Build a frontend link with uid and token for the given page."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    path = f"pages/auth/{page}"
    return f"{settings.FRONTEND_URL}/{path}?uid={uid}&token={token}"


def send_html_email(to, subject, template, context, link):
    """Send an email with HTML and a plain text version with the link."""
    html = render_to_string(template, context)
    text = f"{strip_tags(html).strip()}\n\n{link}"
    email = EmailMultiAlternatives(subject=subject, body=text, to=[to])
    email.attach_alternative(html, "text/html")
    email.send()


def send_activation_email(user):
    """Send the activation email to a new user."""
    link = build_frontend_url(user, "activate.html")
    send_html_email(
        user.email, "Confirm your email", "emails/activation_email.html",
        {"activation_link": link, "user_email": user.email}, link,
    )


def send_password_reset_email(user):
    """Send the password reset email."""
    link = build_frontend_url(user, "confirm_password.html")
    send_html_email(
        user.email, "Reset your Password",
        "emails/password_reset_email.html", {"reset_link": link}, link,
    )


def request_password_reset(email):
    """Send a reset email if an active user with this email exists."""
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is not None:
        send_password_reset_email(user)


def get_user_from_uid(uidb64):
    """Decode the uid from the link and return the user or None."""
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return User.objects.get(pk=user_id)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None


def get_user_with_valid_token(uidb64, token):
    """Return the user if uid and token are valid, otherwise None."""
    user = get_user_from_uid(uidb64)
    if user is None or not default_token_generator.check_token(user, token):
        return None
    return user


def activate_user(uidb64, token):
    """Activate the user if uid and token are valid."""
    user = get_user_with_valid_token(uidb64, token)
    if user is None:
        return False
    user.is_active = True
    user.save(update_fields=["is_active"])
    return True


def reset_password(uidb64, token, new_password):
    """Set the new password if uid and token are valid."""
    user = get_user_with_valid_token(uidb64, token)
    if user is None:
        return False
    user.set_password(new_password)
    user.save(update_fields=["password"])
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
