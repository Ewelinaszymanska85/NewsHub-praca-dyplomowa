from datetime import datetime, timezone as dt_timezone

import feedparser
import requests
from celery import shared_task
from django.db import IntegrityError, transaction

from articles.models import Article
from .models import Source


def determine_article_status(source):
    """
    Ustala status artykułu na podstawie poziomu zaufania źródła.
    """
    if source.trust_level == "TRUSTED":
        return "APPROVED"

    if source.trust_level == "BLOCKED":
        return "REJECTED"

    return "PENDING"


def can_fetch_source(source):
    """
    Sprawdza, czy źródło może być przetwarzane przez agregator RSS.
    """
    return source.is_active and source.trust_level != "BLOCKED"


def extract_published_at(entry):
    """
    Odczytuje datę publikacji z wpisu RSS.

    Używa pól published_parsed i updated_parsed, które feedparser sam
    zamienia na gotową datę (UTC) niezależnie od formatu w kanale.
    Kanały RSS zwykle podają daty w formacie RFC 822
    ("Fri, 05 Sep 2026 10:00:00 GMT"), którego parse_datetime
    z Django nie rozumie (zwraca None).

    Najpierw próbuje published_parsed, a jeśli go nie ma,
    korzysta z updated_parsed.
    """
    for field_name in ("published_parsed", "updated_parsed"):
        parsed = getattr(entry, field_name, None)

        if not parsed:
            continue

        return datetime(*parsed[:6], tzinfo=dt_timezone.utc)

    return None


FEED_TIMEOUT_SECONDS = 10


@shared_task(
    bind=True,
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    max_retries=3,
)
def fetch_feed(self, source_id):
    """
    Pobiera i parsuje pojedyncze źródło RSS, tworząc nowe artykuły
    dla wpisów, których jeszcze nie ma w bazie.

    Pobieranie ma limit czasu (timeout), żeby wolny serwer nie blokował
    workera w nieskończoność. Przy błędzie sieci zadanie ponawia się
    samo (do 3 razy, z rosnącą przerwą).

    Sprawdzenie unikalności po source_url zapobiega duplikatom przy
    wielokrotnym uruchomieniu tego samego zadania. Jeśli dwa zadania
    zapiszą ten sam artykuł jednocześnie, baza (unique) odrzuci drugi
    zapis, a my go po prostu pomijamy.
    """
    try:
        source = Source.objects.get(id=source_id)
    except Source.DoesNotExist:
        return f"Source {source_id} not found"

    if not can_fetch_source(source):
        return f"Source '{source.name}' is inactive or blocked"

    response = requests.get(source.rss_url, timeout=FEED_TIMEOUT_SECONDS)
    response.raise_for_status()

    feed = feedparser.parse(response.content)
    created_count = 0

    for entry in feed.entries:
        link = getattr(entry, "link", None)

        if not link:
            continue

        # Idempotencja: pomijamy wpis, jeśli artykuł o tym samym
        # linku źródłowym już istnieje w bazie.
        if Article.objects.filter(source_url=link).exists():
            continue

        published_at = extract_published_at(entry)

        try:
            # atomic: nieudany zapis nie psuje reszty transakcji
            with transaction.atomic():
                Article.objects.create(
                    title=getattr(entry, "title", "Bez tytułu"),
                    content=getattr(entry, "summary", ""),
                    source_url=link,
                    source=source,
                    status=determine_article_status(source),
                    published_at=published_at,
                )
        except IntegrityError:
            # inne zadanie zdążyło zapisać ten sam artykuł
            continue

        created_count += 1

    return f"Source '{source.name}': created {created_count} new articles"


@shared_task
def fetch_all_active_feeds():
    """
    Zadanie cykliczne wywoływane przez Celery Beat.

    Zleca pobranie każdego aktywnego i niezablokowanego
    źródła RSS jako osobne zadanie.
    """
    active_source_ids = (
        Source.objects.filter(is_active=True)
        .exclude(trust_level="BLOCKED")
        .values_list("id", flat=True)
    )

    for source_id in active_source_ids:
        fetch_feed.delay(source_id)

    return f"Dispatched fetch for {len(active_source_ids)} sources"