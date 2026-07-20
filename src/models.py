
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Match:
    """Represents one line where one search term was found."""

    search_term: str
    line_number: int
    line_text: str


@dataclass
class FileResult:
    """Represents the search result for one SQL file."""

    file_name: str
    file_path: str
    matches: list[Match] = field(default_factory=list)
    error_message: str = ""

    @property
    def has_match(self) -> bool:
        """Return True when the SQL file contains at least one match."""

        return bool(self.matches)

    @property
    def has_error(self) -> bool:
        """Return True when the SQL file could not be read."""

        return bool(self.error_message)

    @property
    def matched_terms(self) -> set[str]:
        """Return the unique search terms found in this SQL file."""

        return {
            match.search_term
            for match in self.matches
        }


@dataclass
class ProjectResult:
    """Represents the complete search result for one project folder."""

    project_path: str
    relative_folder: str
    target_folder: str
    search_terms: list[str] = field(default_factory=list)
    search_logic: str = "ANY"
    status: str = "Not Started"
    files_scanned: int = 0
    error_message: str = ""
    files_with_matches: list[FileResult] = field(default_factory=list)
    files_without_matches: list[FileResult] = field(default_factory=list)
    files_with_errors: list[FileResult] = field(default_factory=list)

    @property
    def total_matches(self) -> int:
        """Return the total number of matching lines in this project."""

        return sum(
            len(file_result.matches)
            for file_result in self.files_with_matches
        )

    @property
    def matched_terms(self) -> set[str]:
        """Return all unique search terms found in this project."""

        terms: set[str] = set()

        for file_result in self.files_with_matches:
            terms.update(file_result.matched_terms)

        return terms

    @property
    def terms_not_found(self) -> set[str]:
        """Return search terms that were not found anywhere in the project."""

        return set(self.search_terms) - self.matched_terms
