import json
import logging
from pathlib import Path
from typing import Optional

from PyQt6.QtGui import QColor

from core.credential_store import ApiKeyStore


logger = logging.getLogger(__name__)


class ThemeManager:
    """管理主题颜色和用户配置。"""

    THEMES = {
        "light": {
            "name": "浅色主题",
            "app_bg": "#F0F2F5",
            "app_fg": "#333333",
            "canvas_bg": "#FFFFFF",
            "colors": {
                "default": QColor("#B0B0B0"), 
                "correct": QColor("#333333"), 
                "error_bg": QColor("#FFCCCC"),
                "error_fg": QColor("#FF0000"),
                "cursor_bg": QColor("#D0D0D0"),
                "skip": QColor("#E0E0E0"),
                "syntax": {
                    "comment": QColor("#008000"),
                    "keyword": QColor("#0000FF"),
                    "string": QColor("#A31515"),
                    "number": QColor("#098658"),
                    "function": QColor("#795E26"),
                    "class": QColor("#267F99"),
                    "tag": QColor("#800000"),
                    "attribute": QColor("#E50000"),
                    "default": QColor("#333333")
                }
            }
        },
        "dark": {
            "name": "深色主题",
            "app_bg": "#1E1E1E",
            "app_fg": "#D4D4D4",
            "canvas_bg": "#252526",
            "colors": {
                "default": QColor("#555555"), 
                "correct": QColor("#D4D4D4"), 
                "error_bg": QColor("#5A1D1D"),
                "error_fg": QColor("#FF8080"),
                "cursor_bg": QColor("#4A4A4A"),
                "skip": QColor("#3A3A3A"),
                "syntax": {
                    "comment": QColor("#6A9955"),
                    "keyword": QColor("#C586C0"),
                    "string": QColor("#CE9178"),
                    "number": QColor("#B5CEA8"),
                    "function": QColor("#DCDCAA"),
                    "class": QColor("#4EC9B0"),
                    "tag": QColor("#569CD6"),
                    "attribute": QColor("#9CDCFE"),
                    "default": QColor("#D4D4D4") 
                }
            }
        }
    }

    def __init__(self, user_data_dir: Optional[Path] = None):
        self.user_data_dir = (
            user_data_dir
            if user_data_dir is not None
            else Path.home() / "Documents" / "CodexRitual_Data"
        )
        self.config_path = self.user_data_dir / "data" / "config.json"

        self.current_theme = "light"
        self.opacity = 1.0
        self.api_key = ""
        self.api_base_url = "https://api.deepseek.com/v1"
        self.ai_model = "deepseek-chat"
        self.api_key_store = ApiKeyStore()
        self._store_api_key_in_config = False

        self._load_config()

    def _load_config(self):
        stored_api_key = self.api_key_store.load()
        self.api_key = stored_api_key or ""
        if not self.config_path.exists():
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict):
                raise ValueError("配置文件根节点必须是对象")

            theme = data.get("theme", "light")
            self.current_theme = theme if theme in self.THEMES else "light"
            self.opacity = min(1.0, max(0.1, float(data.get("opacity", 1.0))))
            legacy_api_key = str(data.get("api_key", ""))
            self.api_key = stored_api_key or legacy_api_key
            self.api_base_url = str(
                data.get("api_base_url", "https://api.deepseek.com/v1")
            )
            self.ai_model = str(data.get("ai_model", "deepseek-chat"))

            if legacy_api_key:
                if stored_api_key or self.api_key_store.save(legacy_api_key):
                    self._store_api_key_in_config = False
                    self.save_preferences()
                else:
                    self._store_api_key_in_config = True
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as error:
            logger.warning("无法读取配置文件 %s: %s", self.config_path, error)

    def save_preferences(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.config_path.with_suffix(".tmp")
        payload = {
            "theme": self.current_theme,
            "opacity": self.opacity,
            "api_base_url": self.api_base_url,
            "ai_model": self.ai_model,
        }
        if self._store_api_key_in_config and self.api_key:
            payload["api_key"] = self.api_key

        try:
            with open(temp_path, "w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=4)
            temp_path.replace(self.config_path)
        except OSError as error:
            logger.error("无法保存配置文件 %s: %s", self.config_path, error)

    def save_api_key(self) -> bool:
        stored_securely = self.api_key_store.save(self.api_key)
        self._store_api_key_in_config = bool(self.api_key) and not stored_securely
        self.save_preferences()
        return stored_securely

    def get_canvas_colors(self) -> dict:
        return self.THEMES[self.current_theme]["colors"]

    def get_stylesheet(self) -> str:
        theme = self.THEMES[self.current_theme]
        return f"""
            QMainWindow, QDialog {{ background-color: {theme['app_bg']}; }}
            QLabel {{ color: {theme['app_fg']}; }}
            QFrame {{ background-color: {theme['app_bg']}; border: 1px solid {theme['canvas_bg']}; border-radius: 5px; }}
            QTextEdit {{ 
                background-color: {theme['canvas_bg']}; 
                color: {theme['app_fg']};
                border: 1px solid #444; 
                border-radius: 5px; 
                padding: 10px; 
            }}
            QPushButton {{
                background-color: {theme['canvas_bg']};
                color: {theme['app_fg']};
                border: 1px solid #666;
                border-radius: 4px;
                padding: 5px 10px;
            }}
            QPushButton:hover {{ background-color: #007ACC; color: white; }}
            /* 保持下拉列表的文字与背景对比度。 */
            QComboBox QAbstractItemView {{
                background-color: { '#333333' if self.current_theme == 'dark' else '#FFFFFF' };
                color: {theme['app_fg']};
                selection-background-color: #007ACC;
            }}
        """
