from __future__ import annotations

from pathlib import Path

from src.models import SearchDocument
from src.parsers import ParserRegistry


class FolderSearcher:
    """
    Recursively searches supported documents inside a folder.

    ParserRegistry determines which parser should read each file.
    """

    def __init__(self, registry: ParserRegistry) -> None:
        self._registry = registry
        self._errors: list[str] = []

    @property
    def errors(self) -> tuple[str, ...]:
        """Return errors encountered during the most recent search."""
        return tuple(self._errors)

    def search(
        self,
        folder_path: Path,
        search_text: str,
        *,
        match_all: bool = False,
    ) -> list[SearchDocument]:
        """
        Search supported files inside a folder and its subfolders.

        Args:
            folder_path:
                Folder to search.

            search_text:
                One or more search terms separated by spaces.

            match_all:
                False means match ANY search term.
                True means match ALL search terms.

        Returns:
            A list of matching SearchDocument objects.

        Raises:
            FileNotFoundError:
                If the selected folder does not exist.

            NotADirectoryError:
                If the supplied path is not a folder.

            ValueError:
                If no search terms were entered.
        """
        folder_path = Path(folder_path)

        if not folder_path.exists():
            raise FileNotFoundError(
                f"Search folder does not exist: {folder_path}"
            )

        if not folder_path.is_dir():
            raise NotADirectoryError(
                f"Expected a folder, but received: {folder_path}"
            )

        keywords = self._prepare_keywords(search_text)

        if not keywords:
            raise ValueError("Enter at least one search term.")

        self._errors.clear()
        matches: list[SearchDocument] = []

        for file_path in sorted(folder_path.rglob("*")):
            if not file_path.is_file():
                continue

            parser = self._registry.get_parser(file_path)

            if parser is None:
                continue

            try:
                document = parser.extract_document(file_path)
            except Exception as error:
                self._errors.append(f"{file_path}: {error}")
                continue

            if self._matches(
                content=document.content,
                keywords=keywords,
                match_all=match_all,
            ):
                matches.append(document)

        return matches

    @staticmethod
    def _prepare_keywords(search_text: str) -> tuple[str, ...]:
        """Normalize and return nonempty search terms."""
        return tuple(
            term.casefold()
            for term in search_text.split()
            if term.strip()
        )

    @staticmethod
    def _matches(
        content: str,
        keywords: tuple[str, ...],
        match_all: bool,
    ) -> bool:
        """Check whether document content matches the search terms."""
        normalized_content = content.casefold()

        if match_all:
            return all(
                keyword in normalized_content
                for keyword in keywords
            )

        return any(
            keyword in normalized_content
            for keyword in keywords
        )