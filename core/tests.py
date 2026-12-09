from django.conf import settings
from django.test import TestCase
from rest_framework import permissions, status
from rest_framework.test import APIClient


class DefaultPermissionsTests(TestCase):
    """Domyślnie API ma być zamknięte dla zapisu przez anonimów."""

    def test_default_permission_class_is_authenticated_or_read_only(self):
        self.assertEqual(
            settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"],
            ("rest_framework.permissions.IsAuthenticatedOrReadOnly",),
        )

    def test_default_permission_blocks_anonymous_write(self):
        permission = permissions.IsAuthenticatedOrReadOnly()

        class FakeRequest:
            method = "POST"
            user = None

        self.assertFalse(permission.has_permission(FakeRequest(), None))

    def test_registration_still_open_for_anonymous(self):
        response = APIClient().post(
            "/api/auth/users/",
            {
                "username": "nowa",
                "password": "Tajne-Haslo-123",
                "re_password": "Tajne-Haslo-123",
            },
        )
        self.assertNotIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )