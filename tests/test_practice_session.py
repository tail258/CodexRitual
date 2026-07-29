import unittest

from core.practice_session import CharacterState, PracticeSession
from core.typing_logic import TypingMapBuilder


def build_session(code, filename="sample.py"):
    return PracticeSession(TypingMapBuilder.build_map(code, filename))


class PracticeSessionTests(unittest.TestCase):
    def test_incorrect_input_advances_and_records_error(self):
        session = build_session("ab")

        result = session.submit("x")

        self.assertEqual(session.current_index, 1)
        self.assertEqual(session.error_count, 1)
        self.assertEqual(
            session.states[0],
            CharacterState.INCORRECT,
        )
        self.assertEqual(result.attempted_characters, 1)

    def test_tab_only_consumes_indentation_spaces(self):
        code_session = build_session("abcd")
        code_result = code_session.submit_indentation()
        space_session = build_session("    value")
        space_result = space_session.submit_indentation()
        inline_space_session = build_session("a    b")
        inline_space_session.submit("a")
        inline_result = inline_space_session.submit_indentation()

        self.assertEqual(code_session.current_index, 0)
        self.assertEqual(code_result.attempted_characters, 0)
        self.assertEqual(space_session.current_index, 4)
        self.assertEqual(space_result.attempted_characters, 4)
        self.assertEqual(inline_space_session.current_index, 1)
        self.assertEqual(inline_result.attempted_characters, 0)

    def test_comment_only_code_is_unavailable(self):
        session = build_session("# comment")

        self.assertFalse(session.has_typable_content)
        self.assertFalse(session.can_accept_input)
        self.assertFalse(session.finished)

    def test_leading_comments_are_skipped(self):
        session = build_session("# note\nvalue = 1")
        skipped_count = next(
            index
            for index, node in enumerate(session.typing_map)
            if not node["is_skip"]
        )

        self.assertEqual(session.current_index, skipped_count)
        self.assertTrue(
            all(
                state == CharacterState.SKIPPED
                for state in session.states[:skipped_count]
            )
        )

    def test_theme_independent_state_survives_progress(self):
        session = build_session("ab")
        session.submit("x")

        self.assertEqual(
            session.states[0],
            CharacterState.INCORRECT,
        )

    def test_backspace_reopens_completed_session(self):
        session = build_session("a")
        session.submit("a")

        self.assertTrue(session.finished)
        session.backspace()
        self.assertFalse(session.finished)
        self.assertEqual(session.current_index, 0)
        self.assertEqual(
            session.states[0],
            CharacterState.PENDING,
        )

    def test_newline_skips_indentation_without_counting_attempts(self):
        session = build_session("\n    value")
        session.submit("\n")

        self.assertEqual(session.current_index, 5)
        self.assertEqual(session.attempt_count, 1)
        self.assertTrue(
            all(
                state == CharacterState.CORRECT
                for state in session.states[:5]
            )
        )
