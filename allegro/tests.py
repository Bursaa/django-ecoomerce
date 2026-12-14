import json
import os
import subprocess
import sys

from django.test import SimpleTestCase


class AllegroEnvironmentTests(SimpleTestCase):
    def run_with_environment(self, environment):
        env = os.environ.copy()
        env.pop("ALLEGRO_ENV", None)
        env["DJANGO_SETTINGS_MODULE"] = "Carshop.settings"
        env["DJANGO_SECRET_KEY"] = "test-key"
        env["ALLEGRO_CLIENT_ID"] = "test-client"
        env["ALLEGRO_SITE_URL"] = "http://127.0.0.1:8000"
        env["OLX_SITE_URL"] = "http://127.0.0.1:8000"
        if environment is not None:
            env["ALLEGRO_ENV"] = environment
        code = (
            "from unittest.mock import patch; "
            "patch('dotenv.load_dotenv', return_value=False).start(); "
            "import django; django.setup(); "
            "from allegro import platform_senders as p; "
            "import json; "
            "print(json.dumps([p.ENV_URL, p.TOKEN_URL, p.get_auth_code().url]))"
        )
        return subprocess.run(
            [sys.executable, "-c", code], env=env, text=True, capture_output=True
        )

    def test_default_sandbox_endpoints(self):
        result = self.run_with_environment(None)
        self.assertEqual(result.returncode, 0, result.stderr)
        api, token, authorization = json.loads(result.stdout)
        self.assertEqual(api, "https://api.allegro.pl.allegrosandbox.pl/")
        self.assertEqual(token, "https://allegro.pl.allegrosandbox.pl/auth/oauth/token")
        self.assertTrue(authorization.startswith("https://allegro.pl.allegrosandbox.pl/auth/oauth/authorize?"))

    def test_production_endpoints(self):
        result = self.run_with_environment("production")
        self.assertEqual(result.returncode, 0, result.stderr)
        api, token, authorization = json.loads(result.stdout)
        self.assertEqual(api, "https://api.allegro.pl/")
        self.assertEqual(token, "https://allegro.pl/auth/oauth/token")
        self.assertTrue(authorization.startswith("https://allegro.pl/auth/oauth/authorize?"))

    def test_invalid_environment_is_rejected(self):
        result = self.run_with_environment("invalid")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ALLEGRO_ENV must be 'sandbox' or 'production'", result.stderr)
