import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication

from core.typing_logic import TypingMapBuilder
from gui.editor_widget import CodePracticeCanvas
from gui.theme_manager import ThemeManager


class EditorWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.theme_manager = ThemeManager(Path(self.temp_dir.name))
        self.canvas = CodePracticeCanvas()
        self.canvas.apply_theme_colors(
            self.theme_manager.get_canvas_colors()
        )

    def tearDown(self):
        self.canvas.close()
        self.temp_dir.cleanup()

    def load(self, code):
        typing_map = TypingMapBuilder.build_map(code, "sample.py")
        self.canvas.load_code_and_map(code, typing_map)

    def test_error_background_survives_theme_change(self):
        self.load("ab")
        self.canvas._process_character_input("x")

        self.theme_manager.current_theme = "dark"
        self.canvas.apply_theme_colors(
            self.theme_manager.get_canvas_colors()
        )

        cursor = self.canvas.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(1, QTextCursor.MoveMode.KeepAnchor)
        background = cursor.charFormat().background().color()
        self.assertEqual(
            background,
            self.theme_manager.get_canvas_colors()["error_bg"],
        )

    def test_comment_only_code_emits_unavailable(self):
        messages = []
        self.canvas.signal_unavailable.connect(messages.append)

        self.load("# comment")

        self.assertEqual(
            messages,
            ["当前文件没有可练习的代码字符。"],
        )

    def test_document_offsets_support_non_bmp_characters(self):
        self.load("😀a")

        self.assertEqual(self.canvas._document_offsets, [0, 2, 3])
        self.canvas._process_character_input("😀")
        self.assertEqual(self.canvas.session.current_index, 1)


if __name__ == "__main__":
    unittest.main()
