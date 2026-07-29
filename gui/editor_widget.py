from PyQt6.QtCore import QPropertyAnimation, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import QTextEdit

from core.practice_session import (
    CharacterState,
    PracticeSession,
    StepResult,
)


class CodePracticeCanvas(QTextEdit):
    """渲染代码并转发输入到练习状态机。"""

    signal_started = pyqtSignal()
    signal_finished = pyqtSignal(int, int)
    signal_unavailable = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_canvas_settings()
        self.session = PracticeSession([])
        self.colors = {}
        self._has_started = False
        self._document_offsets = [0]

        self.scroll_anim = QPropertyAnimation(
            self.verticalScrollBar(),
            b"value",
        )
        self.scroll_anim.setDuration(150)

    def _init_canvas_settings(self) -> None:
        font = QFont("Consolas", 14)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.viewport().setCursor(Qt.CursorShape.BlankCursor)
        self.setCursorWidth(0)
        self.setAcceptRichText(False)

    def apply_theme_colors(self, colors_dict: dict):
        """重绘主题并保留输入结果。"""
        self.colors = colors_dict
        self._redraw_all()

    def load_code_and_map(self, raw_code: str, typing_map: list) -> None:
        if len(raw_code) != len(typing_map):
            raise ValueError("代码文本与练习映射长度不一致")

        self.session = PracticeSession(typing_map)
        self._has_started = False
        self._document_offsets = self._build_document_offsets(raw_code)
        self.setPlainText(raw_code)

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.setTextCursor(cursor)
        self._redraw_all()

        if not self.session.has_typable_content:
            self.signal_unavailable.emit("当前文件没有可练习的代码字符。")

    def keyPressEvent(self, event) -> None:
        key = event.key()

        if key == Qt.Key.Key_Backspace:
            self._handle_backspace()
            return

        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            return

        if not self.session.can_accept_input:
            return

        if key == Qt.Key.Key_Tab:
            self._apply_step(self.session.submit_indentation())
            return

        text = event.text()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            text = "\n"

        for char in text:
            self._process_character_input(char)

    def inputMethodEvent(self, event) -> None:
        """接收 IME 已确认的文本，忽略预编辑内容。"""
        if self.session.can_accept_input:
            for char in event.commitString():
                self._process_character_input(char)

        # 不调用父类，避免预编辑文本写入画布。
        event.accept()

    def _process_character_input(self, input_char: str) -> None:
        if input_char == "\r":
            input_char = "\n"
        self._apply_step(self.session.submit(input_char))

    def _apply_step(self, result: StepResult) -> None:
        if result.attempted_characters and not self._has_started:
            self._has_started = True
            self.signal_started.emit()

        self.setUpdatesEnabled(False)
        for index in result.changed_indices:
            self._render_index(index)
        self._render_virtual_cursor()
        self.setUpdatesEnabled(True)
        self.viewport().update()

        if result.changed_indices:
            self._ensure_cursor_visible()

        if result.finished:
            self.signal_finished.emit(
                self.session.error_count,
                self.session.attempt_count,
            )

    def _handle_backspace(self) -> None:
        old_index = self.session.current_index
        result = self.session.backspace()
        if not result.changed_indices:
            return

        if old_index < len(self.session.typing_map):
            self._render_index(old_index)
        for index in result.changed_indices:
            self._render_index(index)
        self._render_virtual_cursor()
        self._ensure_cursor_visible()

    def _redraw_all(self) -> None:
        if not self.colors or not self.session.typing_map:
            return

        self.setUpdatesEnabled(False)
        for index in range(len(self.session.typing_map)):
            self._render_index(index)
        self._render_virtual_cursor()
        self.setUpdatesEnabled(True)
        self.viewport().update()

    def _render_index(self, index: int) -> None:
        state = self.session.states[index]
        transparent = QColor(Qt.GlobalColor.transparent)

        if state == CharacterState.INCORRECT:
            self._set_format(
                index,
                fg=self.colors["error_fg"],
                bg=self.colors["error_bg"],
            )
        elif state in (CharacterState.CORRECT, CharacterState.SKIPPED):
            self._set_format(
                index,
                fg=self._syntax_color(index),
                bg=transparent,
            )
        else:
            node = self.session.typing_map[index]
            color = self.colors["skip"] if node["is_skip"] else self.colors["default"]
            self._set_format(index, fg=color, bg=transparent)

    def _render_virtual_cursor(self) -> None:
        index = self.session.current_index
        if self.session.can_accept_input:
            self._set_format(index, bg=self.colors["cursor_bg"])

    def _ensure_cursor_visible(self) -> None:
        if not self.session.can_accept_input:
            return

        cursor = self.textCursor()
        cursor.setPosition(
            self._document_offsets[self.session.current_index]
        )
        rect = self.cursorRect(cursor)

        if rect.bottom() > self.viewport().height() - 80:
            current_scroll = self.verticalScrollBar().value()
            self.scroll_anim.stop()
            self.scroll_anim.setStartValue(current_scroll)
            self.scroll_anim.setEndValue(current_scroll + 100)
            self.scroll_anim.start()

    def _set_format(
        self,
        index: int,
        fg: QColor = None,
        bg: QColor = None,
    ) -> None:
        if not 0 <= index < len(self.session.typing_map):
            return

        cursor = self.textCursor()
        cursor.setPosition(self._document_offsets[index])
        cursor.setPosition(
            self._document_offsets[index + 1],
            QTextCursor.MoveMode.KeepAnchor,
        )
        char_format = QTextCharFormat()
        if fg is not None:
            char_format.setForeground(fg)
        if bg is not None:
            char_format.setBackground(bg)
        cursor.mergeCharFormat(char_format)

    def _syntax_color(self, index: int) -> QColor:
        category = self.session.typing_map[index].get("category", "default")
        return self.colors.get("syntax", {}).get(
            category,
            self.colors["correct"],
        )

    @staticmethod
    def _build_document_offsets(text: str):
        offsets = [0]
        position = 0
        for char in text:
            position += 2 if ord(char) > 0xFFFF else 1
            offsets.append(position)
        return offsets
