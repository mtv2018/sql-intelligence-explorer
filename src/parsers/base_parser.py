from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.models import SearchDocument


class BaseParser(ABC):
    """
    Base class for all file parser plugins.

    Every parser must:
        1. Declare its supported extensions.
        2. Extract a SearchDocument from a file.
    """

    @property
    @abstractmethod
    def supported_extensions(self) -> tuple[str, ...]:
        """
        Return supported lowercase file extensions.

        Example:
            (".sql", ".txt")
        """
        raise NotImplementedError

    def can_parse(self, file_path: Path) -> bool:
        """Return True when this parser supports the file."""
        return file_path.suffix.lower() in self.supported_extensions

    @abstractmethod
    def extract_document(self, file_path: Path) -> SearchDocument:
        """Read a file and return a searchable document."""
        raise NotImplementedError