from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from src.models.file_type import FileType


@dataclass(slots=True)
class SearchDocument:
    """
    Represents a searchable document regardless of file type.

    Every parser returns one SearchDocument object.
    """

    file_path: Path
    file_type: FileType
    title: str
    content: str
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def extension(self) -> str:
        """Return the lowercase file extension."""
        return self.file_path.suffix.lower()

    @property
    def filename(self) -> str:
        """Return only the filename."""
        return self.file_path.name