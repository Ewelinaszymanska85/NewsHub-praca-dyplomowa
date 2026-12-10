from rest_framework.throttling import UserRateThrottle


class UrlImportThrottle(UserRateThrottle):
    """
    Dodatkowy, ostrzejszy limit dla importu artykułu z adresu URL.

    Każde takie zapytanie otwiera zewnętrzną stronę i może uruchomić
    kategoryzację AI, więc jest dużo droższe niż zwykły odczyt.
    Limit ustawiamy w REST_FRAMEWORK -> DEFAULT_THROTTLE_RATES["url_import"].
    """

    scope = "url_import"