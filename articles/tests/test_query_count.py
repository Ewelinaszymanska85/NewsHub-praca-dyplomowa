from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from articles.models import Article, Category, Tag

# bez cache, żeby każde żądanie naprawdę pytało bazę
NO_CACHE = {"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}


@override_settings(CACHES=NO_CACHE)
class ArticleListQueryCountTests(TestCase):
    """Liczba zapytań do bazy nie może rosnąć razem z liczbą artykułów (N+1)."""

    def setUp(self):
        self.category = Category.objects.create(name="Technologia")
        self.tag_a = Tag.objects.create(name="python")
        self.tag_b = Tag.objects.create(name="django")

    def create_articles(self, count, start=0):
        for i in range(start, start + count):
            article = Article.objects.create(
                title=f"Artykuł {i}",
                content="Treść",
                status="APPROVED",
                category=self.category,
            )
            article.tags.add(self.tag_a, self.tag_b)

    def count_queries_for_list(self):
        with CaptureQueriesContext(connection) as context:
            response = self.client.get("/api/articles/")
        self.assertEqual(response.status_code, 200)
        return len(context)

    def test_list_returns_category_and_tags_details(self):
        self.create_articles(1)

        response = self.client.get("/api/articles/")
        article = response.json()["results"][0]

        self.assertEqual(article["category_detail"]["name"], "Technologia")
        self.assertEqual(len(article["tags_detail"]), 2)

    def test_list_query_count_does_not_grow_with_articles(self):
        self.create_articles(2)
        queries_for_two = self.count_queries_for_list()

        self.create_articles(8, start=2)
        queries_for_ten = self.count_queries_for_list()

        self.assertEqual(queries_for_two, queries_for_ten)