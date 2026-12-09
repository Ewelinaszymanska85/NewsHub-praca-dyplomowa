from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from ..models import Article, Category, Tag


class ApiPermissionsTests(TestCase):
    """
    Testy uprawnień API: kto może zmieniać kategorie, tagi i źródła RSS
    oraz kto może edytować i usuwać artykuły.
    """

    def setUp(self):
        self.client = APIClient()

        self.author = User.objects.create_user(
            username="autor", password="TestPass123!"
        )
        self.other_user = User.objects.create_user(
            username="inny", password="TestPass123!"
        )
        self.staff = User.objects.create_user(
            username="moderator", password="TestPass123!", is_staff=True
        )

        self.category = Category.objects.create(name="Technologia")
        self.tag = Tag.objects.create(name="python")

        # artykuł zgłoszony przez użytkownika "autor"
        self.article = Article.objects.create(
            title="Artykuł autora",
            content="Treść",
            category=self.category,
            status="APPROVED",
            submitted_by=self.author,
        )

        # artykuł pobrany z RSS - nie ma autora
        self.rss_article = Article.objects.create(
            title="Artykuł z RSS",
            content="Treść",
            category=self.category,
            status="APPROVED",
        )

        self.article_url = f"/api/articles/{self.article.id}/"
        self.rss_article_url = f"/api/articles/{self.rss_article.id}/"

    # ------------------------------------------------------------------
    # Kategorie
    # ------------------------------------------------------------------

    def test_anyone_can_read_categories(self):
        response = self.client.get("/api/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anonymous_cannot_create_category(self):
        response = self.client.post("/api/categories/", {"name": "Sport"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_create_category(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post("/api/categories/", {"name": "Sport"})

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Category.objects.filter(name="Sport").exists())

    def test_staff_can_create_category(self):
        self.client.force_authenticate(user=self.staff)
        response = self.client.post("/api/categories/", {"name": "Sport"})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Category.objects.filter(name="Sport").exists())

    def test_regular_user_cannot_delete_category(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(f"/api/categories/{self.category.id}/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())

    # ------------------------------------------------------------------
    # Tagi
    # ------------------------------------------------------------------

    def test_anonymous_cannot_create_tag(self):
        response = self.client.post("/api/tags/", {"name": "django"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_create_tag(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post("/api/tags/", {"name": "django"})

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Tag.objects.filter(name="django").exists())

    def test_staff_can_create_tag(self):
        self.client.force_authenticate(user=self.staff)
        response = self.client.post("/api/tags/", {"name": "django"})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Tag.objects.filter(name="django").exists())

    # ------------------------------------------------------------------
    # Źródła RSS
    # ------------------------------------------------------------------

    def source_payload(self):
        return {
            "name": "Testowe źródło",
            "rss_url": "https://example.com/rss.xml",
        }

    def test_anonymous_cannot_create_source(self):
        response = self.client.post("/api/source/", self.source_payload())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_create_source(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post("/api/source/", self.source_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_create_source(self):
        self.client.force_authenticate(user=self.staff)
        response = self.client.post("/api/source/", self.source_payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    # ------------------------------------------------------------------
    # Artykuły: edycja i usuwanie
    # ------------------------------------------------------------------

    def test_anyone_can_read_approved_article_detail(self):
        response = self.client.get(self.article_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anonymous_cannot_edit_article(self):
        response = self.client.patch(
            self.article_url,
            {"title": "Zmieniony tytuł", "category": self.category.id},
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_user_cannot_edit_someone_elses_article(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(
            self.article_url,
            {"title": "Zmieniony tytuł", "category": self.category.id},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Artykuł autora")

    def test_other_user_cannot_delete_someone_elses_article(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(self.article_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Article.objects.filter(id=self.article.id).exists())

    def test_author_can_edit_own_article(self):
        self.client.force_authenticate(user=self.author)
        response = self.client.patch(
            self.article_url,
            {"title": "Zmieniony tytuł", "category": self.category.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Zmieniony tytuł")

    def test_author_can_delete_own_article(self):
        self.client.force_authenticate(user=self.author)
        response = self.client.delete(self.article_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Article.objects.filter(id=self.article.id).exists())

    def test_staff_can_delete_any_article(self):
        self.client.force_authenticate(user=self.staff)
        response = self.client.delete(self.article_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Article.objects.filter(id=self.article.id).exists())

    def test_regular_user_cannot_delete_rss_article(self):
        # artykuł z RSS nie ma autora, więc zmieniać go może tylko personel
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(self.rss_article_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Article.objects.filter(id=self.rss_article.id).exists())
