from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.conf import settings
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from articles.scrapers import NoScraperMatched
from articles.throttles import UrlImportThrottle

User = get_user_model()


class ThrottlingSettingsTests(TestCase):
    def test_default_throttle_classes_are_configured(self):
        classes = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"]

        self.assertIn("rest_framework.throttling.AnonRateThrottle", classes)
        self.assertIn("rest_framework.throttling.UserRateThrottle", classes)

    def test_rates_are_configured(self):
        rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]

        self.assertIn("anon", rates)
        self.assertIn("user", rates)
        self.assertIn("url_import", rates)


class ThrottlingBehaviourTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="autor", password="x")

    def test_anonymous_gets_429_after_exceeding_limit(self):
        with patch.object(AnonRateThrottle, "THROTTLE_RATES", {"anon": "2/min"}):
            first = self.client.get("/api/categories/")
            second = self.client.get("/api/categories/")
            third = self.client.get("/api/categories/")

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(third.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("Retry-After", third)

    def test_logged_in_user_gets_429_after_exceeding_limit(self):
        self.client.force_authenticate(user=self.user)

        with patch.object(UserRateThrottle, "THROTTLE_RATES", {"user": "2/min"}):
            codes = [
                self.client.get("/api/categories/").status_code for _ in range(3)
            ]

        self.assertEqual(
            codes,
            [
                status.HTTP_200_OK,
                status.HTTP_200_OK,
                status.HTTP_429_TOO_MANY_REQUESTS,
            ],
        )

    @patch("articles.views.fetch_article_data")
    def test_url_import_has_its_own_stricter_limit(self, mock_fetch):
        mock_fetch.side_effect = NoScraperMatched("nieobsługiwana domena")
        self.client.force_authenticate(user=self.user)

        with patch.object(
            UrlImportThrottle, "THROTTLE_RATES", {"url_import": "2/min"}
        ):
            codes = [
                self.client.post(
                    "/api/articles/fetch-from-url/",
                    {"url": "https://example.com/news"},
                ).status_code
                for _ in range(3)
            ]

        self.assertEqual(
            codes,
            [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_429_TOO_MANY_REQUESTS,
            ],
        )