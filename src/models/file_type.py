from __future__ import annotations

from enum import Enum


class FileType(str, Enum):
    """Supported document categories."""

    SQL = "SQL"
    TEXT = "Text"
    EMAIL = "Email"
    PDF = "PDF"
    WORD = "Word"
    EXCEL = "Excel"
    POWERPOINT = "PowerPoint"
    UNKNOWN = "Unknown"