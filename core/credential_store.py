import importlib
import logging
from typing import Optional


logger = logging.getLogger(__name__)


class ApiKeyStore:
    """通过系统凭据存储读写 API Key。"""

    SERVICE_NAME = "CodexRitual"
    ACCOUNT_NAME = "ai_api_key"

    def __init__(self):
        try:
            self._keyring = importlib.import_module("keyring")
        except ImportError:
            self._keyring = None

    def load(self) -> Optional[str]:
        if self._keyring is None:
            return None

        try:
            return self._keyring.get_password(
                self.SERVICE_NAME,
                self.ACCOUNT_NAME,
            )
        except Exception as error:
            logger.warning("无法读取系统凭据: %s", error)
            return None

    def save(self, api_key: str) -> bool:
        if self._keyring is None:
            logger.warning("未安装 keyring，API Key 仅在当前会话中可用")
            return False

        try:
            if api_key:
                self._keyring.set_password(
                    self.SERVICE_NAME,
                    self.ACCOUNT_NAME,
                    api_key,
                )
            else:
                return self._delete()
            return True
        except Exception as error:
            logger.warning("无法写入系统凭据: %s", error)
            return False

    def _delete(self) -> bool:
        try:
            self._keyring.delete_password(
                self.SERVICE_NAME,
                self.ACCOUNT_NAME,
            )
            return True
        except Exception as error:
            try:
                existing = self._keyring.get_password(
                    self.SERVICE_NAME,
                    self.ACCOUNT_NAME,
                )
                if existing is None:
                    return True
            except Exception:
                pass
            logger.warning("无法删除系统凭据: %s", error)
            return False
