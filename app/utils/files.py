import re
from datetime import datetime
from pathlib import Path

from app.constants import DEFAULT_TIMEZONE


def ensure_directories(paths: list[Path]) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def format_file_size(size_bytes: int) -> str:
    if size_bytes < 0:
        raise ValueError("File size cannot be negative")

    units = ("B", "KB", "MB", "GB", "TB")
    size = float(size_bytes)

    for unit in units:
        if size < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024

    return f"{size:.1f} TB"


def safe_timestamp() -> str:
    return datetime.now(DEFAULT_TIMEZONE).strftime("%Y%m%dT%H%M%SZ")


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    name = name.strip("._")
    return name or f"file_{safe_timestamp()}"
