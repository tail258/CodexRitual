import shutil
from pathlib import Path
from typing import List


SUPPORTED_CODE_SUFFIXES = (
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".java",
    ".go",
    ".rs",
    ".html",
    ".css",
    ".sql",
    ".sh",
    ".txt",
)
CODE_FILE_FILTER = " ".join(
    f"*{suffix}" for suffix in SUPPORTED_CODE_SUFFIXES
)


class SnippetRepository:
    """管理练习代码的扫描、导入和保存。"""

    def __init__(self, snippets_dir: Path):
        self.snippets_dir = snippets_dir

    def list_files(self) -> List[Path]:
        self.snippets_dir.mkdir(parents=True, exist_ok=True)
        return sorted(
            (
                path
                for path in self.snippets_dir.iterdir()
                if path.is_file()
                and path.suffix.lower() in SUPPORTED_CODE_SUFFIXES
            ),
            key=lambda path: path.name.lower(),
        )

    def read(self, file_path: Path) -> str:
        return file_path.read_text(encoding="utf-8")

    def import_file(self, source_path: Path, overwrite: bool = False) -> Path:
        if source_path.suffix.lower() not in SUPPORTED_CODE_SUFFIXES:
            raise ValueError(f"不支持的文件类型: {source_path.suffix or '无后缀'}")

        self.snippets_dir.mkdir(parents=True, exist_ok=True)
        destination = self.snippets_dir / source_path.name

        if destination.exists() and source_path.resolve() == destination.resolve():
            return destination
        if destination.exists() and not overwrite:
            raise FileExistsError(destination)

        shutil.copy2(source_path, destination)
        return destination

    def save_generated(self, original_name: str, code: str) -> Path:
        self.snippets_dir.mkdir(parents=True, exist_ok=True)
        original = Path(original_name or "practice.py")
        extension = original.suffix or ".py"
        base_name = original.stem

        candidate = self.snippets_dir / f"{base_name}_AI_Commented{extension}"
        sequence = 2
        while candidate.exists():
            candidate = self.snippets_dir / (
                f"{base_name}_AI_Commented_{sequence}{extension}"
            )
            sequence += 1

        candidate.write_text(code, encoding="utf-8")
        return candidate
