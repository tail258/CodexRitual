import unittest

from core.ai_bridge import _strip_code_fence
from core.typing_logic import TypingMapBuilder


class CodeFenceTests(unittest.TestCase):
    def test_removes_language_fence(self):
        response = "```python\nprint('ok')\n```"
        self.assertEqual(_strip_code_fence(response), "print('ok')")

    def test_preserves_plain_code(self):
        response = "print('ok')\n"
        self.assertEqual(_strip_code_fence(response), response)


class TypingMapBuilderTests(unittest.TestCase):
    def test_marks_python_comments_as_skippable(self):
        typing_map = TypingMapBuilder.build_map("# note\nvalue = 1", "sample.py")
        comment_nodes = typing_map[:6]

        self.assertTrue(all(node["is_skip"] for node in comment_nodes))
        self.assertTrue(all(node["category"] == "comment" for node in comment_nodes))

    def test_falls_back_for_unknown_extension(self):
        typing_map = TypingMapBuilder.build_map("abc", "sample.unknown")

        self.assertEqual(
            [node["expected_char"] for node in typing_map],
            ["a", "b", "c"],
        )
        self.assertTrue(all(node["category"] == "default" for node in typing_map))

    def test_does_not_append_a_trailing_newline(self):
        typing_map = TypingMapBuilder.build_map("value = 1", "sample.py")

        self.assertEqual(len(typing_map), len("value = 1"))
        self.assertEqual(typing_map[-1]["expected_char"], "1")


if __name__ == "__main__":
    unittest.main()
