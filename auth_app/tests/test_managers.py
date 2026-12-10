"""Tests for the custom user manager."""

from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class UserManagerTests(TestCase):
    """create_user and create_superuser."""

    def test_create_user_without_email_fails(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="Test2026!")

    def test_create_user_uses_email_as_username(self):
        user = User.objects.create_user(
            email="User@Videoflix.ch", password="Test2026!"
        )
        self.assertEqual(user.username, "User@videoflix.ch")
        self.assertFalse(user.is_active)

    def test_create_superuser_is_active_staff(self):
        admin = User.objects.create_superuser(
            email="admin@videoflix.ch", password="Test2026!"
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)

    def test_create_superuser_requires_staff(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@videoflix.ch", password="Test2026!",
                is_staff=False,
            )

    def test_create_superuser_requires_superuser(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@videoflix.ch", password="Test2026!",
                is_superuser=False,
            )