
from __future__ import annotations

#Callable for functions passed into other functions.
#Iterable so the search engine can accept lists, tuples, and similar collections.
from collections.abc import Callable, Iterable
from pathlib import Path

#These classes come from the models.py file you created.
from src.models import FileResult, Match, ProjectResult
from src.utils import (
    build_search_patterns,
    build_target_folder,
    clean_project_paths,
    clean_search_terms,
    normalize_search_logic,
)


ProgressCallback = Callable[[int, int, str], None]
CancelCheck = Callable[[], bool]


def find_sql_files(target_folder: Path) -> list[Path]:
    """
    Recursively find every SQL file inside the target folder.

    This supports extensions such as:
        .sql
        .SQL
        .Sql
    """

    return sorted(
        path
        for path in target_folder.rglob("*")
        if path.is_file()
        and path.suffix.casefold() == ".sql"
    )


def search_sql_file(
    sql_file: Path,
    search_terms: list[str],
    case_sensitive: bool = False,
    whole_word: bool = True,
) -> FileResult:
    """
    Search one SQL file for all requested search terms.

    The result records:
        - Every matching term
        - Every matching line number
        - The complete matching SQL line
        - Any file-reading error
    """

    file_result = FileResult(
        file_name=sql_file.name,
        file_path=str(sql_file),
    )

    patterns = build_search_patterns(
        search_terms=search_terms,
        case_sensitive=case_sensitive,
        whole_word=whole_word,
    )

    try:
        with sql_file.open(
            mode="r",
            encoding="utf-8",
            errors="ignore",
        ) as file_handle:

            for line_number, line in enumerate(
                file_handle,
                start=1,
            ):
                for search_term, pattern in patterns.items():
                    if pattern.search(line):
                        file_result.matches.append(
                            Match(
                                search_term=search_term,
                                line_number=line_number,
                                line_text=line.rstrip(),
                            )
                        )

    except OSError as error:
        file_result.error_message = str(error)

    return file_result


def file_satisfies_search_logic(
    file_result: FileResult,
    search_terms: list[str],
    search_logic: str,
) -> bool:
    """
    Decide whether a SQL file satisfies the selected search logic.

    ANY:
        The file contains at least one search term.

    ALL:
        The file contains every search term somewhere in the same file.
        The terms do not need to appear on the same line.
    """

    logic = normalize_search_logic(search_logic)

    requested_terms = {
        term.casefold()
        for term in search_terms
    }

    found_terms = {
        term.casefold()
        for term in file_result.matched_terms
    }

    if logic == "ANY":
        return bool(found_terms)

    return requested_terms.issubset(found_terms)


def scan_project(
    project_path: str,
    relative_folder: str,
    search_terms: list[str],
    search_logic: str = "ANY",
    case_sensitive: bool = False,
    whole_word: bool = True,
    cancel_check: CancelCheck | None = None,
) -> ProjectResult:
    """
    Scan one project folder.

    The target folder is constructed as:

        <Project Folder>\\<Relative Folder>

    Example:

        Project:
            C:\\Projects\\ProjectA

        Relative folder:
            Documentation\\SQL

        Target:
            C:\\Projects\\ProjectA\\Documentation\\SQL
    """

    cleaned_terms = clean_search_terms(
        "\n".join(search_terms)
    )
    logic = normalize_search_logic(search_logic)

    target_folder = build_target_folder(
        project_path=project_path,
        relative_folder=relative_folder,
    )

    result = ProjectResult(
        project_path=project_path,
        relative_folder=relative_folder,
        target_folder=str(target_folder),
        search_terms=cleaned_terms,
        search_logic=logic,
    )

    project_folder = Path(
        project_path.strip().strip('"').strip("'")
    )

    try:
        if not project_folder.exists():
            result.status = "Project Folder Missing / Inaccessible"
            result.error_message = (
                "The project folder does not exist or cannot be accessed."
            )
            return result

        if not project_folder.is_dir():
            result.status = "Invalid Project Folder"
            result.error_message = (
                "The project path exists but is not a folder."
            )
            return result

        if not target_folder.exists():
            result.status = "Target Folder Missing"
            result.error_message = (
                "The relative target folder was not found "
                "under the project folder."
            )
            return result

        if not target_folder.is_dir():
            result.status = "Invalid Target Folder"
            result.error_message = (
                "The target path exists but is not a folder."
            )
            return result

        sql_files = find_sql_files(target_folder)

    except OSError as error:
        result.status = "Access Denied / Network Error"
        result.error_message = str(error)
        return result

    if not sql_files:
        result.status = "No SQL Files"
        return result

    for sql_file in sql_files:
        if cancel_check is not None and cancel_check():
            result.status = "Stopped"
            return result

        file_result = search_sql_file(
            sql_file=sql_file,
            search_terms=cleaned_terms,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
        )

        result.files_scanned += 1

        if file_result.has_error:
            result.files_with_errors.append(file_result)
            continue

        satisfies_logic = file_satisfies_search_logic(
            file_result=file_result,
            search_terms=cleaned_terms,
            search_logic=logic,
        )

        if satisfies_logic:
            result.files_with_matches.append(file_result)
        else:
            result.files_without_matches.append(file_result)

    if result.status == "Stopped":
        return result

    if result.files_with_matches and result.files_with_errors:
        result.status = "Completed - Match Found, Some File Errors"

    elif result.files_with_matches:
        result.status = "Completed - Match Found"

    elif result.files_with_errors:
        result.status = "Completed - No Match, Some File Errors"

    else:
        result.status = "Completed - No Match"

    return result


def scan_projects(
    project_paths: Iterable[str],
    relative_folder: str,
    search_terms: Iterable[str],
    search_logic: str = "ANY",
    case_sensitive: bool = False,
    whole_word: bool = True,
    progress_callback: ProgressCallback | None = None,
    cancel_check: CancelCheck | None = None,
) -> list[ProjectResult]:
    """
    Scan multiple project folders.

    The function continues to the next project when one project is missing,
    inaccessible, or does not contain the requested target folder.

    The optional progress callback receives:

        current project number
        total project count
        current project path
    """

    cleaned_projects = clean_project_paths(
        "\n".join(project_paths)
    )

    cleaned_terms = clean_search_terms(
        "\n".join(search_terms)
    )

    logic = normalize_search_logic(search_logic)

    if not cleaned_projects:
        raise ValueError(
            "At least one project folder is required."
        )

    if not cleaned_terms:
        raise ValueError(
            "At least one search term is required."
        )

    results: list[ProjectResult] = []
    total_projects = len(cleaned_projects)

    for project_number, project_path in enumerate(
        cleaned_projects,
        start=1,
    ):
        if cancel_check is not None and cancel_check():
            break

        if progress_callback is not None:
            progress_callback(
                project_number,
                total_projects,
                project_path,
            )

        project_result = scan_project(
            project_path=project_path,
            relative_folder=relative_folder,
            search_terms=cleaned_terms,
            search_logic=logic,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
            cancel_check=cancel_check,
        )

        results.append(project_result)

    return results
