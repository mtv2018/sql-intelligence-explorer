from __future__ import annotations

from pathlib import Path

from src.models import FileType, SearchDocument
from src.parsers.base_parser import BaseParser


class TextParser(BaseParser):
    """
    Parser for plain-text and source-code files.

    The parser tries several common encodings so one unreadable file
    does not stop an entire folder search.
    """

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        """Return the file extensions supported by this parser."""
        return (
            ".sql",
            ".txt",
            ".csv",
            ".json",
            ".xml",
            ".log",
            ".py",
            ".md",
        )

    def extract_document(self, file_path: Path) -> SearchDocument:
        """
        Read a text-based file and return a SearchDocument.

        Raises:
            FileNotFoundError: If the file does not exist.
            IsADirectoryError: If the path points to a directory.
            UnicodeError: If none of the supported encodings can read it.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.is_file():
            raise IsADirectoryError(f"Expected a file, but received: {file_path}")

        content, encoding = self._read_text(file_path)

        return SearchDocument(
            file_path=file_path,
            file_type=self._determine_file_type(file_path),
            title=file_path.name,
            content=content,
            metadata={
                "encoding": encoding,
            },
        )

    @staticmethod
    def _read_text(file_path: Path) -> tuple[str, str]:
        """
        Read a file using a sequence of common text encodings.

        Returns:
            A tuple containing the decoded content and encoding name.
        """
        encodings = (
            "utf-8-sig",
            "utf-8",
            "utf-16",
            "cp1252",
        )

        last_error: UnicodeDecodeError | None = None

        for encoding in encodings:
            try:
                content = file_path.read_text(encoding=encoding)
                return content, encoding
            except UnicodeDecodeError as error:
                last_error = error

        raise UnicodeError(
            f"Unable to decode text file using supported encodings: {file_path}"
        ) from last_error

    @staticmethod
    def _determine_file_type(file_path: Path) -> FileType:
        """Return the appropriate FileType for the file extension."""
        if file_path.suffix.lower() == ".sql":
            return FileType.SQL

        return FileType.TEXT