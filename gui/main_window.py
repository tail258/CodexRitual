import json
import logging
import random
import sys
import time
from html import escape
from pathlib import Path

from PyQt6.QtCore import QStandardPaths, Qt, QTimer
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLCDNumber,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.ai_bridge import AITaskWorker
from core.resource_manager import initialize_user_data
from core.snippet_repository import SnippetRepository
from core.typing_logic import TypingMapBuilder
from gui.dialogs import CompletionDialog, SettingsDialog
from gui.editor_widget import CodePracticeCanvas
from gui.theme_manager import ThemeManager


logger = logging.getLogger(__name__)


class CodeRunnerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CodexRitual")
        self.resize(1200, 800)

        if getattr(sys, "frozen", False):
            self.internal_dir = Path(sys._MEIPASS)
        else:
            self.internal_dir = Path(__file__).resolve().parent.parent

        documents_path = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        documents_dir = (
            Path(documents_path)
            if documents_path
            else Path.home() / "Documents"
        )
        self.user_data_dir = documents_dir / "CodexRitual_Data"
        initialize_user_data(self.internal_dir, self.user_data_dir)

        self.base_dir = self.user_data_dir
        self.keyboard_dir = self.base_dir / "assets" / "keyboards"
        self.snippets_dir = self.base_dir / "assets" / "snippets"
        self.quotes_file = self.base_dir / "data" / "quotes.json"
        self.snippet_repository = SnippetRepository(self.snippets_dir)
        self.theme_manager = ThemeManager(self.user_data_dir)
        self.quotes_list = []
        self._workers = set()
        self._close_when_workers_finish = False

        self.start_time = 0.0
        self.timer_running = False
        self.ui_timer = QTimer(self)
        self.ui_timer.timeout.connect(self._update_timer_display)

        self._init_ui()
        self.apply_global_theme()
        self.setWindowOpacity(self.theme_manager.opacity)

        self.canvas.signal_started.connect(self._on_typing_started)
        self.canvas.signal_finished.connect(self._on_typing_finished)
        self.canvas.signal_unavailable.connect(
            self._on_practice_unavailable
        )

        self._load_quotes()
        self._scan_and_load_keyboards()
        self._scan_and_load_snippets()

        self.quote_timer = QTimer(self)
        self.quote_timer.timeout.connect(self._rotate_quote)
        self.quote_timer.start(30000)

    def apply_global_theme(self):
        self.setStyleSheet(self.theme_manager.get_stylesheet())
        self.canvas.apply_theme_colors(
            self.theme_manager.get_canvas_colors()
        )

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)

        top_bar = QHBoxLayout()
        label_snippet = QLabel("当前练习:")
        label_snippet.setStyleSheet(
            "font-weight: bold; font-family: Microsoft YaHei; "
            "font-size: 14px;"
        )

        self.combo_snippet = QComboBox()
        self.combo_snippet.setMinimumWidth(200)
        self.combo_snippet.currentIndexChanged.connect(
            self._on_snippet_changed
        )

        self.lcd_timer = QLCDNumber()
        self.lcd_timer.setSegmentStyle(QLCDNumber.SegmentStyle.Flat)
        self.lcd_timer.setMinimumWidth(120)
        self.lcd_timer.setStyleSheet(
            "color: #007ACC; border: none; font-weight: bold;"
        )
        self.lcd_timer.display("00:00")

        self.btn_toggle_timer = QPushButton("隐藏计时")
        self.btn_toggle_timer.clicked.connect(
            self._toggle_timer_visibility
        )

        self.btn_ai_gen = QPushButton("生成注释副本")
        self.btn_ai_gen.clicked.connect(self._generate_ai_comments)

        self.btn_toggle_ai = QPushButton("隐藏 AI")
        self.btn_toggle_ai.clicked.connect(self._toggle_ai_panel)

        self.btn_toggle_keyboard = QPushButton("键盘图")
        self.btn_toggle_keyboard.clicked.connect(self._toggle_sidebar)

        self.btn_settings = QPushButton("设置")
        self.btn_settings.clicked.connect(self._open_settings)

        top_bar.addWidget(label_snippet)
        top_bar.addWidget(self.combo_snippet)
        top_bar.addWidget(self.lcd_timer)
        top_bar.addWidget(self.btn_toggle_timer)
        top_bar.addWidget(self.btn_ai_gen)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_toggle_ai)
        top_bar.addWidget(self.btn_toggle_keyboard)
        top_bar.addWidget(self.btn_settings)
        main_layout.addLayout(top_bar)

        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)

        self.ai_panel = QWidget()
        ai_layout = QVBoxLayout(self.ai_panel)
        ai_layout.setContentsMargins(0, 0, 10, 0)

        self.chat_display = QTextBrowser()
        self.chat_display.setStyleSheet(
            "font-family: Microsoft YaHei; font-size: 13px;"
        )
        self.chat_display.append(
            "<b>[系统]</b> 配置兼容接口后可使用 AI 问答。"
        )

        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("输入与当前代码有关的问题")
        self.chat_input.returnPressed.connect(self._send_chat_message)

        ai_layout.addWidget(QLabel("AI 问答"))
        ai_layout.addWidget(self.chat_display, stretch=1)
        ai_layout.addWidget(self.chat_input)
        self.main_splitter.addWidget(self.ai_panel)

        right_panel = QWidget()
        workspace_layout = QHBoxLayout(right_panel)
        workspace_layout.setContentsMargins(0, 0, 0, 0)

        self.canvas = CodePracticeCanvas()
        workspace_layout.addWidget(self.canvas, stretch=7)

        self.sidebar_frame = QFrame()
        self.sidebar_frame.setFixedWidth(350)
        sidebar_layout = QVBoxLayout(self.sidebar_frame)
        self.combo_keyboard = QComboBox()
        self.combo_keyboard.currentIndexChanged.connect(
            self._on_keyboard_changed
        )
        sidebar_layout.addWidget(self.combo_keyboard)

        self.img_keyboard = QLabel("没有可用的键盘图")
        self.img_keyboard.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_keyboard.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        sidebar_layout.addWidget(self.img_keyboard, stretch=1)
        workspace_layout.addWidget(self.sidebar_frame, stretch=3)

        self.main_splitter.addWidget(right_panel)
        self.main_splitter.setSizes([300, 900])
        main_layout.addWidget(self.main_splitter, stretch=1)

        self.footer_label = QLabel()
        self.footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.footer_label.setStyleSheet(
            "font-family: Microsoft YaHei; font-size: 13px; "
            "font-style: italic; margin-top: 10px;"
        )
        main_layout.addWidget(self.footer_label)

    def _on_typing_started(self):
        self.start_time = time.time()
        self.timer_running = True
        self.ui_timer.start(100)

    def _update_timer_display(self):
        if not self.timer_running:
            return
        elapsed = time.time() - self.start_time
        minutes, seconds = divmod(int(elapsed), 60)
        self.lcd_timer.display(f"{minutes:02d}:{seconds:02d}")

    def _on_typing_finished(self, error_count: int, attempt_count: int):
        self.timer_running = False
        self.ui_timer.stop()
        total_time = time.time() - self.start_time
        CompletionDialog(
            total_time,
            error_count,
            attempt_count,
            self.base_dir,
            self,
        ).exec()

    def _on_practice_unavailable(self, message: str):
        self.statusBar().showMessage(message)

    def _reset_timer(self):
        self.timer_running = False
        self.ui_timer.stop()
        self.lcd_timer.display("00:00")

    def _load_quotes(self):
        if self.quotes_file.exists():
            try:
                quote_data = json.loads(
                    self.quotes_file.read_text(encoding="utf-8")
                )
                if isinstance(quote_data, list):
                    self.quotes_list = [
                        item
                        for item in quote_data
                        if isinstance(item, dict)
                    ]
            except (OSError, json.JSONDecodeError) as error:
                logger.warning(
                    "无法读取名言文件 %s: %s",
                    self.quotes_file,
                    error,
                )

        if not self.quotes_list:
            self.quotes_list = [
                {
                    "text": "Talk is cheap. Show me the code.",
                    "author": "Linus Torvalds",
                }
            ]
        self._rotate_quote()

    def _rotate_quote(self):
        quote_data = random.choice(self.quotes_list)
        self.footer_label.setText(
            f"{quote_data.get('text', '')} "
            f"—— {quote_data.get('author', '佚名')}"
        )

    def _scan_and_load_snippets(self, selected_path: str = ""):
        snippet_files = self.snippet_repository.list_files()
        self.combo_snippet.blockSignals(True)
        self.combo_snippet.clear()

        for file_path in snippet_files:
            self.combo_snippet.addItem(file_path.name, str(file_path))

        if not snippet_files:
            self.combo_snippet.addItem("没有可用的代码文件", "")

        selected_index = 0
        if selected_path:
            selected_index = self.combo_snippet.findData(selected_path)
            if selected_index < 0:
                selected_index = 0
        self.combo_snippet.setCurrentIndex(selected_index)
        self.combo_snippet.blockSignals(False)
        self._on_snippet_changed(selected_index)

    def _on_snippet_changed(self, index: int):
        if index < 0:
            return
        file_path_text = self.combo_snippet.itemData(index)
        if not file_path_text:
            self._reset_timer()
            self.canvas.load_code_and_map("", [])
            return

        self._reset_timer()
        self.statusBar().clearMessage()
        file_path = Path(file_path_text)
        try:
            raw_code = self.snippet_repository.read(file_path)
            typing_map = TypingMapBuilder.build_map(
                raw_code,
                file_path.name,
            )
            self.canvas.load_code_and_map(raw_code, typing_map)
        except (OSError, UnicodeError, ValueError) as error:
            QMessageBox.warning(
                self,
                "读取失败",
                f"无法加载代码文件:\n{error}",
            )

    def _open_settings(self):
        dialog = SettingsDialog(
            self.theme_manager,
            self.snippet_repository,
            self,
        )
        dialog.snippet_imported.connect(self._on_snippet_imported)
        dialog.exec()

    def _on_snippet_imported(self, file_path: str):
        self._scan_and_load_snippets(file_path)

    def _toggle_sidebar(self):
        self.sidebar_frame.setVisible(
            not self.sidebar_frame.isVisible()
        )

    def _toggle_ai_panel(self):
        visible = not self.ai_panel.isVisible()
        self.ai_panel.setVisible(visible)
        self.btn_toggle_ai.setText("隐藏 AI" if visible else "显示 AI")

    def _toggle_timer_visibility(self):
        visible = not self.lcd_timer.isVisible()
        self.lcd_timer.setVisible(visible)
        self.btn_toggle_timer.setText(
            "隐藏计时" if visible else "显示计时"
        )

    def _scan_and_load_keyboards(self):
        self.combo_keyboard.clear()
        if not self.keyboard_dir.exists():
            return

        image_files = sorted(
            (
                path
                for path in self.keyboard_dir.iterdir()
                if path.suffix.lower() in {".png", ".jpg", ".jpeg"}
            ),
            key=lambda path: path.name.lower(),
        )
        for image_path in image_files:
            self.combo_keyboard.addItem(
                image_path.name,
                str(image_path),
            )

    def _on_keyboard_changed(self, index: int):
        if index < 0:
            return
        pixmap = QPixmap(self.combo_keyboard.itemData(index))
        if not pixmap.isNull():
            self.img_keyboard.setPixmap(
                pixmap.scaled(
                    320,
                    800,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def _generate_ai_comments(self):
        current_code = self.canvas.toPlainText()
        if not current_code.strip():
            QMessageBox.warning(
                self,
                "无法生成注释",
                "当前没有可处理的代码。",
            )
            return

        api_key = self.theme_manager.api_key
        if not api_key:
            QMessageBox.warning(
                self,
                "缺少 API Key",
                "请先在设置中填写 API Key。",
            )
            return

        prompt_path = self.base_dir / "data" / "ai_skill.txt"
        system_prompt = (
            "为代码添加简洁的中文注释，只输出代码，不使用 Markdown。"
        )
        try:
            if prompt_path.exists():
                system_prompt = prompt_path.read_text(encoding="utf-8")
        except OSError as error:
            logger.warning("无法读取 AI 提示词 %s: %s", prompt_path, error)

        self.btn_ai_gen.setEnabled(False)
        self.btn_ai_gen.setText("正在生成...")
        self.chat_display.append(
            "<br><b>[系统]</b> 正在请求注释副本。"
        )

        worker = AITaskWorker(
            provider_type="openai_compatible",
            api_key=api_key,
            base_url=self.theme_manager.api_base_url,
            model_name=self.theme_manager.ai_model,
            context_code=current_code,
            prompt_text=system_prompt,
            task_type="comment",
        )
        self._start_worker(
            worker,
            self._on_ai_success,
            self._on_ai_error,
        )

    def _on_ai_success(self, new_code: str):
        self.btn_ai_gen.setEnabled(True)
        self.btn_ai_gen.setText("生成注释副本")
        try:
            save_path = self.snippet_repository.save_generated(
                self.combo_snippet.currentText(),
                new_code,
            )
        except OSError as error:
            self._on_ai_error(f"无法保存生成结果: {error}")
            return

        self._scan_and_load_snippets(str(save_path))
        self.chat_display.append(
            "<br><b>[系统]</b> 注释副本已保存并载入。"
        )

    def _on_ai_error(self, error_message: str):
        self.btn_ai_gen.setEnabled(True)
        self.btn_ai_gen.setText("生成注释副本")
        safe_error = escape(error_message)
        QMessageBox.critical(self, "AI 请求失败", error_message)
        self.chat_display.append(
            f"<br><b>[错误]</b> {safe_error}"
        )

    def _send_chat_message(self):
        user_text = self.chat_input.text().strip()
        if not user_text:
            return

        self.chat_display.append(
            f"<br><b>问题:</b> {escape(user_text)}"
        )
        self.chat_input.clear()

        api_key = self.theme_manager.api_key
        if not api_key:
            self.chat_display.append(
                "<br><b>[错误]</b> 请先在设置中填写 API Key。"
            )
            return

        self.chat_input.setEnabled(False)
        self.chat_display.append("<i>正在请求回复...</i>")
        worker = AITaskWorker(
            provider_type="openai_compatible",
            api_key=api_key,
            base_url=self.theme_manager.api_base_url,
            model_name=self.theme_manager.ai_model,
            context_code=self.canvas.toPlainText(),
            prompt_text=user_text,
            task_type="chat",
        )
        self._start_worker(
            worker,
            self._on_chat_success,
            self._on_chat_error,
        )

    def _on_chat_success(self, reply_text: str):
        formatted_reply = escape(reply_text).replace("\n", "<br>")
        self.chat_display.append(
            f"<br><b>AI:</b> {formatted_reply}"
        )
        self._restore_chat_input()

    def _on_chat_error(self, error_message: str):
        self.chat_display.append(
            f"<br><b>[错误]</b> {escape(error_message)}"
        )
        self._restore_chat_input()

    def _restore_chat_input(self):
        self.chat_input.setEnabled(True)
        self.chat_input.setFocus()
        scrollbar = self.chat_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _start_worker(self, worker, success_handler, error_handler):
        self._workers.add(worker)
        worker.signal_finished.connect(success_handler)
        worker.signal_error.connect(error_handler)
        worker.finished.connect(
            lambda worker=worker: self._release_worker(worker)
        )
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _release_worker(self, worker):
        self._workers.discard(worker)
        if self._close_when_workers_finish and not self._workers:
            QTimer.singleShot(0, self.close)

    def closeEvent(self, event):
        running_workers = [
            worker for worker in self._workers if worker.isRunning()
        ]
        if running_workers:
            self._close_when_workers_finish = True
            self.statusBar().showMessage(
                "AI 请求仍在进行，完成后自动关闭。"
            )
            event.ignore()
            return
        event.accept()
