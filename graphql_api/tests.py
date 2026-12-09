from django.test import TestCase

from articles.models import Article
from graphql_api.schema import schema


class GraphQLArticlesTests(TestCase):
    """GraphQL ma pokazywać tylko zatwierdzone artykuły."""

    def setUp(self):
        Article.objects.create(
            title="Zatwierdzony", content="Treść", status="APPROVED"
        )
        Article.objects.create(
            title="Oczekujący", content="Treść", status="PENDING"
        )
        Article.objects.create(
            title="Odrzucony", content="Treść", status="REJECTED"
        )

    def run_query(self):
        result = schema.execute_sync("{ articles { title status } }")
        self.assertIsNone(result.errors)
        return result.data["articles"]

    def test_graphql_returns_only_approved_articles(self):
        articles = self.run_query()

        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0]["title"], "Zatwierdzony")

    def test_graphql_hides_pending_and_rejected_articles(self):
        titles = [a["title"] for a in self.run_query()]

        self.assertNotIn("Oczekujący", titles)
        self.assertNotIn("Odrzucony", titles)
