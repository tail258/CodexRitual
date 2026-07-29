from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List


class CharacterState(Enum):
    PENDING = "pending"
    CORRECT = "correct"
    INCORRECT = "incorrect"
    SKIPPED = "skipped"


@dataclass
class StepResult:
    changed_indices: List[int] = field(default_factory=list)
    attempted_characters: int = 0
    finished: bool = False


class PracticeSession:
    """维护练习进度和逐字符输入结果。"""

    def __init__(self, typing_map: List[Dict[str, Any]]):
        self.typing_map = typing_map
        self.states = [CharacterState.PENDING for _ in typing_map]
        self.current_index = 0
        self.attempt_count = 0
        self.error_count = 0
        self.has_typable_content = any(
            not node["is_skip"] for node in typing_map
        )
        self.finished = False
        self._skip_comments()

    def submit(self, input_char: str) -> StepResult:
        if not self.can_accept_input:
            return StepResult(finished=self.finished)

        index = self.current_index
        expected_char = self.typing_map[index]["expected_char"]
        is_correct = input_char == expected_char
        self.states[index] = (
            CharacterState.CORRECT
            if is_correct
            else CharacterState.INCORRECT
        )
        self.current_index += 1
        self.attempt_count += 1
        if not is_correct:
            self.error_count += 1

        changed = [index]
        if is_correct and input_char == "\n":
            changed.extend(self._skip_indentation())
        changed.extend(self._skip_comments())

        self._update_finished()
        return StepResult(
            changed_indices=changed,
            attempted_characters=1,
            finished=self.finished,
        )

    def submit_indentation(self, limit: int = 4) -> StepResult:
        if not self.can_accept_input:
            return StepResult(finished=self.finished)

        changed = []
        while (
            len(changed) < limit
            and self.current_index < len(self.typing_map)
            and self.typing_map[self.current_index]["expected_char"] == " "
            and not self.typing_map[self.current_index]["is_skip"]
            and self._is_indentation_position()
        ):
            index = self.current_index
            self.states[index] = CharacterState.CORRECT
            self.current_index += 1
            self.attempt_count += 1
            changed.append(index)

        attempted_characters = len(changed)
        if attempted_characters:
            changed.extend(self._skip_comments())
            self._update_finished()

        return StepResult(
            changed_indices=changed,
            attempted_characters=attempted_characters,
            finished=self.finished,
        )

    def backspace(self) -> StepResult:
        if self.current_index <= 0 or not self.has_typable_content:
            return StepResult(finished=self.finished)

        index = self.current_index - 1
        while index >= 0 and self.typing_map[index]["is_skip"]:
            index -= 1

        if index < 0:
            return StepResult(finished=self.finished)

        self.states[index] = CharacterState.PENDING
        self.current_index = index
        self.finished = False
        return StepResult(changed_indices=[index])

    @property
    def can_accept_input(self) -> bool:
        return (
            self.has_typable_content
            and not self.finished
            and self.current_index < len(self.typing_map)
        )

    @property
    def accuracy(self) -> float:
        if self.attempt_count == 0:
            return 0.0
        correct_attempts = self.attempt_count - self.error_count
        return correct_attempts / self.attempt_count

    def _skip_indentation(self) -> List[int]:
        changed = []
        while (
            self.current_index < len(self.typing_map)
            and self.typing_map[self.current_index]["expected_char"] == " "
            and not self.typing_map[self.current_index]["is_skip"]
        ):
            index = self.current_index
            self.states[index] = CharacterState.CORRECT
            self.current_index += 1
            changed.append(index)
        return changed

    def _skip_comments(self) -> List[int]:
        changed = []
        while (
            self.current_index < len(self.typing_map)
            and self.typing_map[self.current_index]["is_skip"]
        ):
            index = self.current_index
            self.states[index] = CharacterState.SKIPPED
            self.current_index += 1
            changed.append(index)
        return changed

    def _update_finished(self):
        self.finished = (
            self.has_typable_content
            and self.current_index >= len(self.typing_map)
        )

    def _is_indentation_position(self) -> bool:
        line_start = self.current_index
        while (
            line_start > 0
            and self.typing_map[line_start - 1]["expected_char"] != "\n"
        ):
            line_start -= 1

        return all(
            node["expected_char"] in {" ", "\t"}
            for node in self.typing_map[line_start:self.current_index + 1]
        )
