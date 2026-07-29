import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gui.theme_manager import ThemeManager


class FakeApiKeyStore:
    def __init__(self, stored_key=None, save_result=True):
        self.stored_key = stored_key
        self.saved_key = None
        self.save_result = save_result
        self.save_calls = 0

    def load(self):
        return self.stored_key

    def save(self, api_key):
        self.save_calls += 1
        self.saved_key = api_key
        return self.save_result


class ThemeManagerTests(unittest.TestCase):
    def test_keeps_api_key_out_of_config_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = FakeApiKeyStore()
            with patch("gui.theme_manager.ApiKeyStore", return_value=store):
                manager = ThemeManager(Path(temp_dir))
                manager.api_key = "secret"
                manager.save_api_key()

            data = json.loads(manager.config_path.read_text(encoding="utf-8"))
            self.assertNotIn("api_key", data)
            self.assertEqual(store.saved_key, "secret")

    def test_migrates_legacy_api_key(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "data" / "config.json"
            config_path.parent.mkdir(parents=True)
            config_path.write_text(
                json.dumps({"api_key": "legacy-secret"}),
                encoding="utf-8",
            )

            store = FakeApiKeyStore()
            with patch("gui.theme_manager.ApiKeyStore", return_value=store):
                manager = ThemeManager(Path(temp_dir))

            data = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(manager.api_key, "legacy-secret")
            self.assertEqual(store.saved_key, "legacy-secret")
            self.assertNotIn("api_key", data)

    def test_keeps_legacy_key_when_secure_storage_fails(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "data" / "config.json"
            config_path.parent.mkdir(parents=True)
            config_path.write_text(
                json.dumps({"api_key": "legacy-secret"}),
                encoding="utf-8",
            )

            store = FakeApiKeyStore(save_result=False)
            with patch("gui.theme_manager.ApiKeyStore", return_value=store):
                manager = ThemeManager(Path(temp_dir))
                manager.current_theme = "dark"
                manager.save_preferences()

            data = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(data["api_key"], "legacy-secret")

    def test_preference_save_does_not_write_credentials(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = FakeApiKeyStore(stored_key="secret")
            with patch("gui.theme_manager.ApiKeyStore", return_value=store):
                manager = ThemeManager(Path(temp_dir))
                manager.opacity = 0.8
                manager.save_preferences()

            self.assertEqual(store.save_calls, 0)

    def test_corrupt_config_does_not_hide_stored_key(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "data" / "config.json"
            config_path.parent.mkdir(parents=True)
            config_path.write_text("[]", encoding="utf-8")

            store = FakeApiKeyStore(stored_key="stored-secret")
            with patch("gui.theme_manager.ApiKeyStore", return_value=store):
                with self.assertLogs("gui.theme_manager", level="WARNING"):
                    manager = ThemeManager(Path(temp_dir))

            self.assertEqual(manager.api_key, "stored-secret")


if __name__ == "__main__":
    unittest.main()
