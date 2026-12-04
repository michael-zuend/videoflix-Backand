"""Helper functions of the auth app."""

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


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
        "emails/activation_email.html", {"activation_link": url}
    )
    email = EmailMultiAlternatives(
        subject="Confirm your email",
        body=f"Activate your account: {url}",
        to=[user.email],
    )
    email.attach_alternative(html, "text/html")
    email.send()

    