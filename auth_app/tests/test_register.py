"""Tests for registration and account activation."""

from django.contrib.auth import get_user_model
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

REGISTER_URL = "/api/register/"
PASSWORD = "Testpasswort2026!"


class RegisterTests(APITestCase):
    """POST /api/register/"""

    def register(self, email="new@videoflix.ch", confirm=PASSWORD):
        """Send a registration request with the given data."""
        data = {
            "email": email,
            "password": PASSWORD,
            "confirmed_password": confirm,
        }
        return self.client.post(REGISTER_URL, data, format="json")

    def test_register_creates_inactive_user(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)
        user = User.objects.get(email="new@videoflix.ch")
        self.assertFalse(user.is_active)

    def test_register_fails_when_passwords_differ(self):
        response = self.register(confirm="Anderes2026!")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_fails_when_email_exists(self):
        User.objects.create_user(email="new@videoflix.ch", password=PASSWORD)
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ActivateTests(APITestCase):
    """GET /api/activate/<uidb64>/<token>/"""

    def setUp(self):
        response = self.client.post(
            REGISTER_URL,
            {
                "email": "new@videoflix.ch",
                "password": PASSWORD,
                "confirmed_password": PASSWORD,
            },
            format="json",
        )
        self.user = User.objects.get(email="new@videoflix.ch")
        self.uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        self.token = response.data["token"]

    def test_activate_with_valid_token(self):
        url = f"/api/activate/{self.uid}/{self.token}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)

    def test_activate_with_wrong_token(self):
        url = f"/api/activate/{self.uid}/falsch/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)