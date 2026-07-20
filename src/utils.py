
from __future__ import annotations

import re
from pathlib import Path


def clean_project_paths(raw_text: str) -> list[str]:
    """
    Convert pasted project paths into a clean, duplicate-free list.

    The user enters one full project path per line.
    Blank lines are removed.
    Duplicate paths are removed while preserving the original order.
    """

    cleaned_paths: list[str] = []
    seen_paths: set[str] = set()

    for line in raw_text.splitlines():
        cleaned_path = line.strip().strip('"').strip("'")

        if not cleaned_path:
            continue

        comparison_key = cleaned_path.casefold()

        if comparison_key not in seen_paths:
            seen_paths.add(comparison_key)
            cleaned_paths.append(cleaned_path)

    return cleaned_paths


def clean_search_terms(raw_text: str) -> list[str]:
    """
    Convert a multiline search-terms box into a clean list.

    The user enters one search term per line.
    Blank lines and duplicate terms are removed.
    """

    cleaned_terms: list[str] = []
    seen_terms: set[str] = set()

    for line in raw_text.splitlines():
        cleaned_term = line.strip().strip('"').strip("'")

        if not cleaned_term:
            continue

        comparison_key = cleaned_term.casefold()

        if comparison_key not in seen_terms:
            seen_terms.add(comparison_key)
            cleaned_terms.append(cleaned_term)

    return cleaned_terms


def clean_relative_folder(relative_folder: str) -> Path:
    """
    Validate a folder path that is relative to each project folder.

    Valid examples:
        Documentation
        Documentation\\SQL
        Documentation\\Database\\Queries
        Source\\SQL
    """

    cleaned_folder = relative_folder.strip().strip('"').strip("'")

    if not cleaned_folder:
        raise ValueError("The relative folder path cannot be blank.")

    relative_path = Path(cleaned_folder)

    if relative_path.is_absolute():
        raise ValueError(
            "Enter a relative folder path, not a complete path. "
            r"Example: Documentation\SQL"
        )

    if ".." in relative_path.parts:
        raise ValueError(
            "The relative folder path cannot contain '..'."
        )

    return relative_path


def build_target_folder(
    project_path: str,
    relative_folder: str,
) -> Path:
    """
    Combine a project folder with the relative folder entered by the user.

    Example:
        project_path:
            C:\\Projects\\ProjectA

        relative_folder:
            Documentation\\SQL

        result:
            C:\\Projects\\ProjectA\\Documentation\\SQL
    """

    cleaned_project = project_path.strip().strip('"').strip("'")

    if not cleaned_project:
        raise ValueError("The project path cannot be blank.")

    project = Path(cleaned_project)
    relative = clean_relative_folder(relative_folder)

    return project / relative


def build_search_patterns(
    search_terms: list[str],
    case_sensitive: bool = False,
    whole_word: bool = True,
) -> dict[str, re.Pattern[str]]:
    """
    Build one regular-expression pattern for each search term.

    The dictionary key is the original search term.
    The dictionary value is its compiled search pattern.
    """

    if not search_terms:
        raise ValueError("At least one search term is required.")

    patterns: dict[str, re.Pattern[str]] = {}

    flags = 0 if case_sensitive else re.IGNORECASE

    for search_term in search_terms:
        cleaned_term = search_term.strip()

        if not cleaned_term:
            continue

        escaped_term = re.escape(cleaned_term)

        if whole_word:
            expression = (
                rf"(?<![A-Za-z0-9_])"
                rf"{escaped_term}"
                rf"(?![A-Za-z0-9_])"
            )
        else:
            expression = escaped_term

        patterns[cleaned_term] = re.compile(
            expression,
            flags,
        )

    if not patterns:
        raise ValueError("At least one valid search term is required.")

    return patterns


def normalize_search_logic(search_logic: str) -> str:
    """
    Validate and normalize the selected search mode.

    Supported values:
        ANY
        ALL
    """

    normalized = search_logic.strip().upper()

    if normalized not in {"ANY", "ALL"}:
        raise ValueError(
            "Search logic must be either 'ANY' or 'ALL'."
        )

    return normalized
