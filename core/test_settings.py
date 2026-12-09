import os
import runpy
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

SETTINGS_FILE = Path(__file__).resolve().parent / "settings.py"


def load_settings(**env):
    """
    Wczytuje core/settings.py od nowa z podanymi zmiennymi środowiskowymi
    (bez prawdziwego środowiska i bez pliku .env) i zwraca ustawienia.
    """
    with patch.dict(os.environ, env, clear=True):
        with patch("dotenv.load_dotenv"):
            return runpy.run_path(str(SETTINGS_FILE))


class SecuritySettingsTests(SimpleTestCase):
    def test_debug_is_off_by_default(self):
        loaded = load_settings(SECRET_KEY="tajny")

        self.assertFalse(loaded["DEBUG"])

    def test_debug_can_be_turned_on_explicitly(self):
        loaded = load_settings(SECRET_KEY="tajny", DEBUG="True")

        self.assertTrue(loaded["DEBUG"])

    def test_secret_key_is_taken_from_environment(self):
        loaded = load_settings(SECRET_KEY="moj-klucz")

        self.assertEqual(loaded["SECRET_KEY"], "moj-klucz")

    def test_missing_secret_key_stops_app_when_debug_is_off(self):
        with self.assertRaises(ImproperlyConfigured):
            load_settings()

    def test_missing_secret_key_is_allowed_in_debug_mode(self):
        loaded = load_settings(DEBUG="True")

        self.assertTrue(loaded["SECRET_KEY"])


class DatabaseHostSettingsTests(SimpleTestCase):
    def db_host(self, **env):
        env.setdefault("SECRET_KEY", "tajny")
        return load_settings(**env)["DATABASES"]["default"]["HOST"]

    def test_db_host_is_used(self):
        self.assertEqual(self.db_host(DB_HOST="baza"), "baza")

    def test_old_database_host_name_still_works(self):
        self.assertEqual(self.db_host(DATABASE_HOST="stara-baza"), "stara-baza")

    def test_db_host_wins_over_database_host(self):
        self.assertEqual(
            self.db_host(DB_HOST="nowa", DATABASE_HOST="stara"),
            "nowa",
        )

    def test_default_host_is_localhost(self):
        self.assertEqual(self.db_host(), "localhost")