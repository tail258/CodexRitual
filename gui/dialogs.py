import random
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QMovie
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from core.snippet_repository import CODE_FILE_FILTER, SnippetRepository


class SettingsDialog(QDialog):
    snippet_imported = pyqtSignal(str)

    def __init__(
        self,
        theme_manager,
        snippet_repository: SnippetRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumWidth(420)
        self.theme_manager = theme_manager
        self.snippet_repository = snippet_repository
        self._saved_api_key = theme_manager.api_key

        layout = QFormLayout(self)

        self.combo_theme = QComboBox()
        self.combo_theme.addItem("浅色", "light")
        self.combo_theme.addItem("深色", "dark")
        theme_index = self.combo_theme.findData(
            self.theme_manager.current_theme
        )
        if theme_index >= 0:
            self.combo_theme.setCurrentIndex(theme_index)
        self.combo_theme.currentIndexChanged.connect(
            self._on_theme_changed
        )
        layout.addRow("界面主题:", self.combo_theme)

        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(10, 100)
        self.slider_opacity.setValue(
            int(self.theme_manager.opacity * 100)
        )
        self.slider_opacity.valueChanged.connect(
            self._on_opacity_changed
        )
        layout.addRow("窗口透明度:", self.slider_opacity)

        self.input_api_key = QLineEdit()
        self.input_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_api_key.setPlaceholderText("OpenAI 兼容接口的 API Key")
        self.input_api_key.setText(self.theme_manager.api_key)
        self.input_api_key.textChanged.connect(
            self._on_api_key_changed
        )
        layout.addRow("API Key:", self.input_api_key)

        self.input_base_url = QLineEdit()
        self.input_base_url.setPlaceholderText(
            "例如: https://api.deepseek.com/v1"
        )
        self.input_base_url.setText(self.theme_manager.api_base_url)
        self.input_base_url.textChanged.connect(
            self._on_base_url_changed
        )
        layout.addRow("接口地址:", self.input_base_url)

        self.combo_model = QComboBox()
        self.combo_model.setEditable(True)
        self.combo_model.addItems([
            "deepseek-chat",
            "deepseek-reasoner",
            "gpt-4o",
            "moonshot-v1-8k",
        ])
        self.combo_model.setCurrentText(self.theme_manager.ai_model)
        self.combo_model.currentTextChanged.connect(
            self._on_model_changed
        )
        layout.addRow("模型名称:", self.combo_model)

        self.btn_import = QPushButton("导入本地代码")
        self.btn_import.clicked.connect(self._import_code)
        layout.addRow("练习代码:", self.btn_import)

        self.finished.connect(self._save_settings)

    def _on_theme_changed(self, index):
        self.theme_manager.current_theme = self.combo_theme.itemData(index)
        parent = self.parent()
        if parent is not None:
            parent.apply_global_theme()

    def _on_opacity_changed(self, value):
        opacity = value / 100.0
        self.theme_manager.opacity = opacity
        parent = self.parent()
        if parent is not None:
            parent.setWindowOpacity(opacity)

    def _on_api_key_changed(self, text):
        self.theme_manager.api_key = text.strip()

    def _on_base_url_changed(self, text):
        self.theme_manager.api_base_url = text.strip()

    def _on_model_changed(self, text):
        self.theme_manager.ai_model = text.strip()

    def _save_settings(self, _result=None):
        if self.theme_manager.api_key != self._saved_api_key:
            stored_securely = self.theme_manager.save_api_key()
            self._saved_api_key = self.theme_manager.api_key
            if self.theme_manager.api_key and not stored_securely:
                QMessageBox.warning(
                    self.parent(),
                    "密钥存储提示",
                    "系统凭据存储不可用，API Key 已回退保存到配置文件。",
                )
        else:
            self.theme_manager.save_preferences()

    def _import_code(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择练习代码",
            "",
            f"代码文件 ({CODE_FILE_FILTER});;所有文件 (*)",
        )
        if not file_path:
            return

        source_path = Path(file_path)
        try:
            destination = self.snippet_repository.import_file(source_path)
        except FileExistsError:
            answer = QMessageBox.question(
                self,
                "覆盖文件",
                f"'{source_path.name}' 已存在，是否覆盖？",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            destination = self.snippet_repository.import_file(
                source_path,
                overwrite=True,
            )
        except OSError as error:
            QMessageBox.critical(
                self,
                "导入失败",
                f"无法导入文件: {error}",
            )
            return
        except ValueError as error:
            QMessageBox.warning(self, "无法导入", str(error))
            return

        self.snippet_imported.emit(str(destination))
        QMessageBox.information(
            self,
            "导入完成",
            f"已导入 '{destination.name}'。",
        )


class CompletionDialog(QDialog):
    def __init__(
        self,
        time_spent: float,
        error_count: int,
        attempt_count: int,
        base_dir: Path,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("练习完成")
        self.setFixedSize(400, 350)
        self.setStyleSheet(
            "background-color: #2E2E2E; color: white;"
        )
        layout = QVBoxLayout(self)

        self.lbl_anim = QLabel()
        self.lbl_anim.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_anim)
        self._load_animation(base_dir)

        accuracy = (
            (attempt_count - error_count) / attempt_count * 100
            if attempt_count
            else 0.0
        )
        lbl_stats = QLabel(
            f"耗时: {time_spent:.2f} 秒\n"
            f"输入字符: {attempt_count}\n"
            f"错误输入: {error_count}\n"
            f"输入准确率: {accuracy:.1f}%"
        )
        lbl_stats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_stats.setStyleSheet(
            "font-size: 16px; font-weight: bold; margin-top: 15px;"
        )
        layout.addWidget(lbl_stats)

    def _load_animation(self, base_dir: Path):
        animation_dir = base_dir / "assets" / "animations"
        gifs = (
            [
                path
                for path in animation_dir.iterdir()
                if path.suffix.lower() == ".gif"
            ]
            if animation_dir.exists()
            else []
        )

        if not gifs:
            self.lbl_anim.setText("练习完成")
            return

        self.movie = QMovie(str(random.choice(gifs)))
        self.movie.setScaledSize(QSize(240, 180))
        self.lbl_anim.setMovie(self.movie)
        self.movie.start()
