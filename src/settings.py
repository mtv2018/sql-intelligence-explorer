from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


APP_NAME = "SQL Intelligence Explorer"
APP_VERSION = "1.1.0"
APP_AUTHOR = "Minhthu Vo"
APP_COPYRIGHT = "© 2026 Minhthu Vo"
GITHUB_USERNAME = "mtv2018"


@dataclass
class AppSettings:
    """Settings remembered between application sessions."""

    project_paths: list[str] = field(default_factory=list)
    search_terms: list[str] = field(
        default_factory=lambda: ["householed_id"]
    )
    relative_folder: str = "Documentation"
    search_logic: str = "ANY"
    whole_word: bool = True
    case_sensitive: bool = False
    window_geometry: str = "1280x820"


def get_settings_folder() -> Path:
    """Return the user-specific application settings folder."""

    if os.name == "nt":
        base_folder = Path(
            os.environ.get("APPDATA", str(Path.home()))
        )
    else:
        base_folder = Path.home() / ".config"

    settings_folder = base_folder / APP_NAME
    settings_folder.mkdir(parents=True, exist_ok=True)

    return settings_folder


def get_settings_file() -> Path:
    """Return the full settings-file path."""

    return get_settings_folder() / "settings.json"


def load_settings() -> AppSettings:
    """Load saved settings or return defaults."""

    settings_file = get_settings_file()

    if not settings_file.exists():
        return AppSettings()

    try:
        saved_data = json.loads(
            settings_file.read_text(encoding="utf-8")
        )

        return AppSettings(
            project_paths=list(
                saved_data.get("project_paths", [])
            ),
            search_terms=list(
                saved_data.get(
                    "search_terms",
                    ["householed_id"],
                )
            ),
            relative_folder=str(
                saved_data.get(
                    "relative_folder",
                    "Documentation",
                )
            ),
            search_logic=str(
                saved_data.get("search_logic", "ANY")
            ),
            whole_word=bool(
                saved_data.get("whole_word", True)
            ),
            case_sensitive=bool(
                saved_data.get("case_sensitive", False)
            ),
            window_geometry=str(
                saved_data.get(
                    "window_geometry",
                    "1280x820",
                )
            ),
        )

    except (
        OSError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
    ):
        return AppSettings()


def save_settings(settings: AppSettings) -> Path:
    """Save settings to a JSON file."""

    settings_file = get_settings_file()

    settings_file.write_text(
        json.dumps(
            asdict(settings),
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return settings_file


def reset_settings() -> AppSettings:
    """Delete saved settings and return defaults."""

    settings_file = get_settings_file()

    try:
        settings_file.unlink(missing_ok=True)
    except OSError:
        pass

    return AppSettings()