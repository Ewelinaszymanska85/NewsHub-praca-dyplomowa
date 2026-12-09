from django.contrib.auth import get_user_model
from django.test import TestCase

from articles.models import Article, Notification

User = get_user_model()


class NotificationSignalTests(TestCase):
    """Powiadomienie dla adminów tylko przy zgłoszeniu od użytkownika."""

    def setUp(self):
        self.user = User.objects.create_user(username="autor", password="x")

    def test_notification_created_for_user_submitted_pending_article(self):
        article = Article.objects.create(
            title="Zgłoszenie",
            content="Treść",
            status="PENDING",
            submitted_by=self.user,
        )

        self.assertEqual(Notification.objects.filter(article=article).count(), 1)

    def test_no_notification_for_pending_article_without_author(self):
        # np. artykuł dodany skryptem albo z RSS, bez autora
        article = Article.objects.create(
            title="Bez autora",
            content="Treść",
            status="PENDING",
        )

        self.assertEqual(Notification.objects.filter(article=article).count(), 0)

    def test_no_notification_for_approved_article(self):
        article = Article.objects.create(
            title="Zatwierdzony",
            content="Treść",
            status="APPROVED",
            submitted_by=self.user,
        )

        self.assertEqual(Notification.objects.filter(article=article).count(), 0)

    def test_no_second_notification_when_article_is_updated(self):
        article = Article.objects.create(
            title="Zgłoszenie",
            content="Treść",
            status="PENDING",
            submitted_by=self.user,
        )

        article.title = "Zmieniony tytuł"
        article.save()

        self.assertEqual(Notification.objects.filter(article=article).count(), 1)