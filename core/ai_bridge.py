import importlib
from typing import Dict, List

import httpx
from PyQt6.QtCore import QThread, pyqtSignal


def _strip_code_fence(text: str) -> str:
    """移除模型返回的外层 Markdown 代码围栏。"""
    stripped = text.strip()
    if not stripped.startswith("```"):
        return text

    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


class AITaskWorker(QThread):
    signal_finished = pyqtSignal(str)
    signal_error = pyqtSignal(str)

    def __init__(
        self,
        provider_type: str,
        api_key: str,
        base_url: str,
        model_name: str,
        context_code: str,
        prompt_text: str,
        task_type: str = "comment",
    ):
        super().__init__()
        self.provider_type = provider_type
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.context_code = context_code
        self.prompt_text = prompt_text
        self.task_type = task_type

    def run(self):
        try:
            if self.provider_type != "openai_compatible":
                self.signal_error.emit(f"暂未支持的 AI 引擎: {self.provider_type}")
                return

            openai = importlib.import_module("openai")
            timeout = httpx.Timeout(60.0, connect=15.0)

            with httpx.Client(timeout=timeout) as http_client:
                client = openai.OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url,
                    http_client=http_client,
                    max_retries=1,
                )

                try:
                    messages = self._build_messages()
                    response = client.chat.completions.create(
                        model=self.model_name,
                        messages=messages,
                        stream=False,
                        temperature=0.3,
                    )
                finally:
                    client.close()

            result_text = response.choices[0].message.content or ""
            if self.task_type == "comment":
                result_text = _strip_code_fence(result_text)

            if not result_text.strip():
                raise ValueError("AI 返回了空内容")

            self.signal_finished.emit(result_text)
        except Exception as e:
            self.signal_error.emit(str(e))

    def _build_messages(self) -> List[Dict[str, str]]:
        if self.task_type == "comment":
            return [
                {"role": "system", "content": self.prompt_text},
                {"role": "user", "content": self.context_code},
            ]

        return [
            {
                "role": "system",
                "content": (
                    "根据当前代码上下文，简明回答编程问题。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"【当前代码上下文】:\n{self.context_code}"
                    f"\n\n【问题】:\n{self.prompt_text}"
                ),
            },
        ]
