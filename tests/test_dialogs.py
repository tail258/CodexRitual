import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QMainWindow

from core.snippet_repository import SnippetRepository
from gui.dialogs import SettingsDialog
from gui.theme_manager import ThemeManager


class MemoryKeyStore:
    def __init__(self):
        self.saved_values = []

    def load(self):
        return None

    def save(self, value):
        self.saved_values.append(value)
        return True


class ParentWindow(QMainWindow):
    def apply_global_theme(self):
        pass


class SettingsDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.manager = ThemeManager(root)
        self.store = MemoryKeyStore()
        self.manager.api_key_store = self.store
        self.parent = ParentWindow()
        self.dialog = SettingsDialog(
            self.manager,
            SnippetRepository(root / "snippets"),
            self.parent,
        )

    def tearDown(self):
        self.dialog.close()
        self.parent.close()
        self.temp_dir.cleanup()

    def test_opacity_changes_do_not_write_credentials(self):
        for value in range(80, 91):
            self.dialog.slider_opacity.setValue(value)

        self.assertEqual(self.store.saved_values, [])

    def test_changed_key_is_saved_once_when_dialog_finishes(self):
        self.dialog.input_api_key.setText("secret")
        self.dialog.reject()

        self.assertEqual(self.store.saved_values, ["secret"])


if __name__ == "__main__":
    unittest.main()
