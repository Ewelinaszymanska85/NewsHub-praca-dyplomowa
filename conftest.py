import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_cache_between_tests():
    """
    Czyści cache przed każdym testem.

    Cache (Redis) przechowuje m.in. liczniki throttlingu i odpowiedzi
    z cache_page. Bez czyszczenia jeden test mógłby wyczerpać limity
    zapytań albo podać nieaktualną odpowiedź następnemu testowi.
    """
    cache.clear()
    yield