"""Tests for login, logout and token refresh with JWT cookies."""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

PASSWORD = "Testpasswort2026!"


class LoginTests(APITestCase):
    """POST /api/login/"""

    def setUp(self):
        self.user = User.objects.create_user(
            email="user@videoflix.ch", password=PASSWORD, is_active=True
        )

    def login(self, password=PASSWORD):
        """Send a login request for the test user."""
        data = {"email": "user@videoflix.ch", "password": password}
        return self.client.post("/api/login/", data, format="json")

    def test_login_sets_httponly_cookies(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertTrue(response.cookies["refresh_token"]["httponly"])

    def test_login_fails_with_wrong_password(self):
        response = self.login(password="Falsch2026!")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_fails_for_inactive_user(self):
        self.user.is_active = False
        self.user.save()
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LogoutAndRefreshTests(APITestCase):
    """POST /api/logout/ and POST /api/token/refresh/"""

    def setUp(self):
        User.objects.create_user(
            email="user@videoflix.ch", password=PASSWORD, is_active=True
        )
        data = {"email": "user@videoflix.ch", "password": PASSWORD}
        self.client.post("/api/login/", data, format="json")
        self.refresh = self.client.cookies["refresh_token"].value

    def test_refresh_returns_new_access_cookie(self):
        response = self.client.post("/api/token/refresh/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", response.cookies)

    def test_refresh_without_cookie(self):
        self.client.cookies.clear()
        response = self.client.post("/api/token/refresh/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_refresh_with_invalid_token(self):
        self.client.cookies["refresh_token"] = "kaputt"
        response = self.client.post("/api/token/refresh/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token(self):
        response = self.client.post("/api/logout/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.cookies["refresh_token"] = self.refresh
        response = self.client.post("/api/token/refresh/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_cookie(self):
        self.client.cookies.clear()
        response = self.client.post("/api/logout/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)