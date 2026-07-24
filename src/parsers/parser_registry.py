from __future__ import annotations

from pathlib import Path

from src.parsers.base_parser import BaseParser


class ParserRegistry:
    """
    Stores parser plugins and selects the correct parser for a file.
    """

    def __init__(self) -> None:
        self._parsers: list[BaseParser] = []

    def register(self, parser: BaseParser) -> None:
        """
        Register a parser plugin.

        Raises:
            ValueError: If another parser already supports the same extension.
        """
        existing_extensions = {
            extension
            for registered_parser in self._parsers
            for extension in registered_parser.supported_extensions
        }

        duplicate_extensions = (
            set(parser.supported_extensions) & existing_extensions
        )

        if duplicate_extensions:
            duplicate_list = ", ".join(sorted(duplicate_extensions))
            raise ValueError(
                f"A parser is already registered for: {duplicate_list}"
            )

        self._parsers.append(parser)

    def get_parser(self, file_path: Path) -> BaseParser | None:
        """
        Return the parser that supports the file.

        Returns None when no registered parser supports the extension.
        """
        for parser in self._parsers:
            if parser.can_parse(file_path):
                return parser

        return None

    def can_parse(self, file_path: Path) -> bool:
        """Return True when a registered parser supports the file."""
        return self.get_parser(file_path) is not None

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        """Return all registered extensions in alphabetical order."""
        extensions = {
            extension
            for parser in self._parsers
            for extension in parser.supported_extensions
        }

        return tuple(sorted(extensions))

    def __len__(self) -> int:
        """Return the number of registered parser plugins."""
        return len(self._parsers)