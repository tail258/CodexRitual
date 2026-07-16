import unittest

from core.typing_logic import TypingMapBuilder


class TypingMapBuilderTests(unittest.TestCase):
    @staticmethod
    def _mapped_text(code: str, filename: str) -> str:
        return "".join(
            node["expected_char"]
            for node in TypingMapBuilder.build_map(code, filename)
        )

    def test_does_not_add_trailing_newline(self):
        code = "value = 42"
        self.assertEqual(self._mapped_text(code, "example.py"), code)

    def test_preserves_multiple_trailing_newlines(self):
        code = "value = 42\n\n"
        self.assertEqual(self._mapped_text(code, "example.py"), code)

    def test_plain_text_fallback_preserves_input(self):
        code = "第一行\n\n"
        self.assertEqual(self._mapped_text(code, "example.unknown"), code)


if __name__ == "__main__":
    unittest.main()
