
from __future__ import annotations

import csv
from pathlib import Path

from src.models import FileResult, ProjectResult


def prepare_output_folder(output_folder: str | Path) -> Path:
    """
    Create the output folder when it does not already exist.

    Returns the output folder as a Path object.
    """

    folder = Path(output_folder).expanduser()
    folder.mkdir(parents=True, exist_ok=True)

    return folder


def get_all_readable_files(
    project_result: ProjectResult,
) -> list[FileResult]:
    """
    Return every SQL file that was read successfully.

    This includes:
        - Files satisfying the selected ANY or ALL logic
        - Files not satisfying the selected logic
    """

    return (
        project_result.files_with_matches
        + project_result.files_without_matches
    )


def count_all_observed_matches(
    project_result: ProjectResult,
) -> int:
    """
    Count every matching occurrence found in readable SQL files.

    This is especially important for ALL logic.

    A file may contain some search terms but not every term. Such a file
    does not satisfy ALL, but the terms that were found should still be
    included in the search-term summary.
    """

    return sum(
        len(file_result.matches)
        for file_result in get_all_readable_files(project_result)
    )


def export_detailed_matches(
    results: list[ProjectResult],
    output_folder: str | Path,
    file_name: str = "detailed_matches.csv",
) -> Path:
    """
    Export matching SQL lines from files that satisfy the selected logic.

    ANY:
        A file is included when it contains at least one search term.

    ALL:
        A file is included only when it contains every search term.
    """

    folder = prepare_output_folder(output_folder)
    output_path = folder / file_name

    with output_path.open(
        mode="w",
        newline="",
        encoding="utf-8-sig",
    ) as file_handle:
        writer = csv.writer(file_handle)

        writer.writerow(
            [
                "Project Folder",
                "Relative Folder",
                "Target Folder",
                "Search Logic",
                "SQL File",
                "Full SQL Path",
                "Search Term",
                "Line Number",
                "Matching SQL",
            ]
        )

        for project_result in results:
            for file_result in project_result.files_with_matches:
                for match in file_result.matches:
                    writer.writerow(
                        [
                            project_result.project_path,
                            project_result.relative_folder,
                            project_result.target_folder,
                            project_result.search_logic,
                            file_result.file_name,
                            file_result.file_path,
                            match.search_term,
                            match.line_number,
                            match.line_text,
                        ]
                    )

    return output_path.absolute()


def export_project_audit(
    results: list[ProjectResult],
    output_folder: str | Path,
    file_name: str = "project_audit.csv",
) -> Path:
    """
    Export one audit row for every project folder.

    This report distinguishes:
        - Match found
        - No match
        - Missing project folder
        - Missing target folder
        - No SQL files
        - File-reading errors
        - Network or access errors
    """

    folder = prepare_output_folder(output_folder)
    output_path = folder / file_name

    with output_path.open(
        mode="w",
        newline="",
        encoding="utf-8-sig",
    ) as file_handle:
        writer = csv.writer(file_handle)

        writer.writerow(
            [
                "Project Folder",
                "Relative Folder",
                "Target Folder",
                "Search Logic",
                "Search Terms",
                "Status",
                "Files Scanned",
                "Files Satisfying Logic",
                "Files Not Satisfying Logic",
                "Files With Errors",
                "Qualified Matches",
                "All Observed Matches",
                "Project Error",
            ]
        )

        for project_result in results:
            writer.writerow(
                [
                    project_result.project_path,
                    project_result.relative_folder,
                    project_result.target_folder,
                    project_result.search_logic,
                    " | ".join(project_result.search_terms),
                    project_result.status,
                    project_result.files_scanned,
                    len(project_result.files_with_matches),
                    len(project_result.files_without_matches),
                    len(project_result.files_with_errors),
                    project_result.total_matches,
                    count_all_observed_matches(project_result),
                    project_result.error_message,
                ]
            )

    return output_path.absolute()


def export_term_summary(
    results: list[ProjectResult],
    output_folder: str | Path,
    file_name: str = "search_term_summary.csv",
) -> Path:
    """
    Export one summary row for each requested search term.

    The summary counts a term whenever it was found in a readable SQL file,
    even when that file did not satisfy ALL logic.
    """

    folder = prepare_output_folder(output_folder)
    output_path = folder / file_name

    ordered_terms: list[str] = []
    seen_terms: set[str] = set()

    for project_result in results:
        for search_term in project_result.search_terms:
            comparison_key = search_term.casefold()

            if comparison_key not in seen_terms:
                seen_terms.add(comparison_key)
                ordered_terms.append(search_term)

    with output_path.open(
        mode="w",
        newline="",
        encoding="utf-8-sig",
    ) as file_handle:
        writer = csv.writer(file_handle)

        writer.writerow(
            [
                "Search Term",
                "Projects Containing Term",
                "Files Containing Term",
                "Total Occurrences",
                "Status",
            ]
        )

        for search_term in ordered_terms:
            comparison_term = search_term.casefold()

            projects_found: set[str] = set()
            files_found: set[str] = set()
            total_occurrences = 0

            for project_result in results:
                for file_result in get_all_readable_files(
                    project_result
                ):
                    term_found_in_file = False

                    for match in file_result.matches:
                        if match.search_term.casefold() == comparison_term:
                            total_occurrences += 1
                            term_found_in_file = True

                    if term_found_in_file:
                        projects_found.add(
                            project_result.project_path
                        )
                        files_found.add(
                            file_result.file_path
                        )

            status = (
                "Found"
                if total_occurrences > 0
                else "Not Found"
            )

            writer.writerow(
                [
                    search_term,
                    len(projects_found),
                    len(files_found),
                    total_occurrences,
                    status,
                ]
            )

    return output_path.absolute()


def export_all_results(
    results: list[ProjectResult],
    output_folder: str | Path = "Output",
) -> dict[str, Path]:
    """
    Export all Version 1 reports.

    Returns a dictionary containing the paths of the created files.
    """

    if not results:
        raise ValueError(
            "There are no search results to export."
        )

    files_created = {
        "detailed_matches": export_detailed_matches(
            results=results,
            output_folder=output_folder,
        ),
        "project_audit": export_project_audit(
            results=results,
            output_folder=output_folder,
        ),
        "search_term_summary": export_term_summary(
            results=results,
            output_folder=output_folder,
        ),
    }

    return files_created
