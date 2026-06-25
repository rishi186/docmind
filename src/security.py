import re
import os
import html
from pathlib import Path

MAX_COLLECTION_NAME_LENGTH = 64
MAX_FILE_SIZE_MB = 50
MAX_FILES_PER_UPLOAD = 20
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "text/plain",
    "text/markdown",
    "application/octet-stream",
}

_COLLECTION_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]{0,63}$")


def sanitize_collection_name(name: str) -> str:
    if not name:
        raise ValueError("Collection name cannot be empty")
    name = name.strip()
    if len(name) > MAX_COLLECTION_NAME_LENGTH:
        raise ValueError(f"Collection name too long (max {MAX_COLLECTION_NAME_LENGTH} chars)")
    if not _COLLECTION_NAME_PATTERN.match(name):
        raise ValueError(
            "Collection name must be alphanumeric with underscores or hyphens, "
            "max 64 characters, and must start with an alphanumeric character"
        )
    if ".." in name or "/" in name or "\\" in name:
        raise ValueError("Collection name contains invalid path characters")
    return name


def sanitize_filename(filename: str) -> str:
    if not filename:
        raise ValueError("Filename cannot be empty")
    filename = os.path.basename(filename)
    if not filename:
        raise ValueError("Invalid filename")
    return filename


def validate_file_extension(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"File type '{suffix}' not allowed. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    return suffix


def validate_file_size(content: bytes) -> None:
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(f"File too large ({size_mb:.1f}MB). Max allowed: {MAX_FILE_SIZE_MB}MB")


def validate_file_count(file_count: int) -> None:
    if file_count > MAX_FILES_PER_UPLOAD:
        raise ValueError(f"Too many files ({file_count}). Max allowed: {MAX_FILES_PER_UPLOAD}")


def validate_file_path(path: str, base_dir: str) -> str:
    base = os.path.abspath(base_dir)
    target = os.path.abspath(path)
    if not target.startswith(base + os.sep) and target != base:
        raise ValueError(f"Path '{path}' is outside the allowed directory")
    return target


def escape_html(text: str) -> str:
    if text is None:
        return ""
    return html.escape(str(text), quote=True)


def validate_test_questions_path(path: str) -> str:
    if not path:
        raise ValueError("Test questions path cannot be empty")
    if ".." in path or os.path.isabs(path):
        raise ValueError("Test questions path must be a relative path without '..'")
    base = os.path.abspath(os.getcwd())
    full = os.path.abspath(os.path.join(base, path))
    if not full.startswith(base + os.sep) and full != base:
        raise ValueError("Test questions path is outside the allowed directory")
    return path
