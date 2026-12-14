import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class EnvironmentSettingsTests(unittest.TestCase):
    def run_settings(self, dotenv_content, overrides=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings_dir = root / "Carshop"
            settings_dir.mkdir()
            settings_path = settings_dir / "settings.py"
            shutil.copyfile(Path(__file__).with_name("settings.py"), settings_path)
            (root / ".env").write_text(dotenv_content, encoding="utf-8")
            env = os.environ.copy()
            for name in ("DJANGO_SECRET_KEY", "DJANGO_DEBUG", "DJANGO_ALLOWED_HOSTS"):
                env.pop(name, None)
            if overrides:
                env.update(overrides)
            code = (
                "import json, runpy, sys; "
                "s = runpy.run_path(sys.argv[1]); "
                "print(json.dumps([s['SECRET_KEY'], s['DEBUG'], s['ALLOWED_HOSTS']]))"
            )
            return subprocess.run(
                [sys.executable, "-c", code, str(settings_path)],
                env=env, text=True, capture_output=True,
            )

    def test_reads_dotenv_and_respects_environment_override(self):
        result = self.run_settings(
            "DJANGO_SECRET_KEY=file-key\nDJANGO_DEBUG=True\n"
            "DJANGO_ALLOWED_HOSTS=localhost, example.test\n",
            {"DJANGO_SECRET_KEY": "environment-key"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            ["environment-key", True, ["localhost", "example.test"]],
        )

    def test_missing_secret_is_rejected(self):
        result = self.run_settings("DJANGO_SECRET_KEY=\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY must be set", result.stderr)

    def test_invalid_debug_is_rejected(self):
        result = self.run_settings("DJANGO_SECRET_KEY=test-key\nDJANGO_DEBUG=maybe\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_DEBUG must be True or False", result.stderr)

    def test_marketplace_settings_use_environment(self):
        env = os.environ.copy()
        env.update({
            "ALLEGRO_ENV": "sandbox",
            "ALLEGRO_CLIENT_ID": "allegro-id",
            "ALLEGRO_CLIENT_SECRET": "allegro-secret",
            "ALLEGRO_SITE_URL": "https://allegro.example.test",
            "OLX_CLIENT_ID": "olx-id",
            "OLX_CLIENT_SECRET": "olx-secret",
            "OLX_SITE_URL": "https://olx.example.test/",
        })
        code = (
            "import json, sys, types; "
            "m = types.ModuleType('store.models'); "
            "m.Product = m.Token = m.Information = object; "
            "sys.modules['store.models'] = m; "
            "from allegro import platform_senders as a; "
            "from olx import platform_senders as o; "
            "print(json.dumps([a.CLIENT_ID, a.CLIENT_SECRET, a.REDIRECT_URI, "
            "o.CLIENT_ID, o.CLIENT_SECRET, o.REDIRECT_URI]))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], env=env, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            "allegro-id", "allegro-secret", "https://allegro.example.test/allegro/Auth_callback",
            "olx-id", "olx-secret", "https://olx.example.test/olx/Auth_callback/",
        ])
