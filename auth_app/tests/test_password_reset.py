"""Tests for the password reset request and confirmation."""

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

PASSWORD = "Testpasswort2026!"
NEW_PASSWORD = "NeuesPasswort2026!"


class PasswordResetTests(APITestCase):
    """POST /api/password_reset/"""

    def setUp(self):
        User.objects.create_user(
            email="user@videoflix.ch", password=PASSWORD, is_active=True
        )

    def test_reset_sends_email_to_active_user(self):
        data = {"email": "user@videoflix.ch"}
        response = self.client.post("/api/password_reset/", data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

    def test_reset_hides_unknown_email(self):
        data = {"email": "unknown@videoflix.ch"}
        response = self.client.post("/api/password_reset/", data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)


class PasswordConfirmTests(APITestCase):
    """POST /api/password_confirm/<uidb64>/<token>/"""

    def setUp(self):
        self.user = User.objects.create_user(
            email="user@videoflix.ch", password=PASSWORD, is_active=True
        )
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        self.url = f"/api/password_confirm/{uid}/{token}/"

    def confirm(self, confirm_password=NEW_PASSWORD):
        """Send the new password to the confirm endpoint."""
        data = {
            "new_password": NEW_PASSWORD,
            "confirm_password": confirm_password,
        }
        return self.client.post(self.url, data, format="json")

    def test_confirm_sets_new_password(self):
        response = self.confirm()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_confirm_token_works_only_once(self):
        self.confirm()
        response = self.confirm()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_confirm_fails_when_passwords_differ(self):
        response = self.confirm(confirm_password="Anderes2026!")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)