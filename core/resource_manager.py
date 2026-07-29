import shutil
from pathlib import Path


def initialize_user_data(internal_dir: Path, user_data_dir: Path) -> None:
    """补齐用户目录中缺失的内置资源。"""
    user_data_dir.mkdir(parents=True, exist_ok=True)

    for folder in ("assets", "data"):
        source_root = internal_dir / folder
        if not source_root.exists():
            continue

        for source_path in source_root.rglob("*"):
            relative_path = source_path.relative_to(source_root)
            destination = user_data_dir / folder / relative_path
            if source_path.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            elif not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_path, destination)
