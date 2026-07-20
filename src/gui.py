
from __future__ import annotations

import os
import threading
import time
import tkinter as tk
import webbrowser
from collections import defaultdict
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from src.resources import resource_path
from src.exporter import export_all_results
from src.models import ProjectResult
from src.search_engine import scan_projects
from src.settings import (
    APP_AUTHOR,
    APP_NAME,
    APP_VERSION,
    GITHUB_USERNAME,
    AppSettings,
    load_settings,
    reset_settings,
    save_settings,
)
from src.utils import (
    clean_project_paths,
    clean_relative_folder,
    clean_search_terms,
)


GITHUB_URL = f"https://github.com/{GITHUB_USERNAME}"
OUTPUT_FOLDER_NAME = "Output"


class SQLIntelligenceExplorerApp:
    """Main desktop interface for SQL Intelligence Explorer."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.settings = load_settings()

        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry(self.settings.window_geometry)
        self.root.minsize(1000, 680)

        self.search_results: list[ProjectResult] = []
        self.stop_requested = False
        self.total_projects_for_search = 0
        self.search_started_at: float | None = None

        self.relative_folder_var = tk.StringVar(
            value=self.settings.relative_folder
        )
        self.search_logic_var = tk.StringVar(
            value=self.settings.search_logic
        )
        self.case_sensitive_var = tk.BooleanVar(
            value=self.settings.case_sensitive
        )
        self.whole_word_var = tk.BooleanVar(
            value=self.settings.whole_word
        )

        self.status_var = tk.StringVar(
            value="Ready"
        )

        self.progress_text_var = tk.StringVar(
            value="No search running."
        )

        self._set_application_icon()
        self._build_menu_bar()
        self._build_gui()
        self._restore_saved_text()
        self._configure_window_close()

    def _set_application_icon(self) -> None:
        """Set the main-window icon when the ICO resource is available."""

        icon_path = resource_path(
            r"assets\sql_intelligence_explorer_icon.ico"
        )

        if not icon_path.exists():
            return

        try:
            self.root.iconbitmap(str(icon_path))
        except tk.TclError:
            pass

    def _build_menu_bar(self) -> None:
        """Create the File, Search, and Help menus."""

        menu_bar = tk.Menu(self.root)

        file_menu = tk.Menu(
            menu_bar,
            tearoff=False,
        )
        file_menu.add_command(
            label="Clear Project Paths",
            command=self.clear_project_paths,
        )
        file_menu.add_command(
            label="Load Search Terms...",
            command=self.load_search_terms,
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Export CSV Reports...",
            command=self.export_results,
        )
        file_menu.add_command(
            label="Open Output Folder",
            command=self.open_output_folder,
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Save Settings",
            command=self.save_current_settings,
        )
        file_menu.add_command(
            label="Reset Saved Settings",
            command=self.reset_saved_settings,
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Exit",
            command=self.close_application,
        )

        menu_bar.add_cascade(
            label="File",
            menu=file_menu,
        )

        search_menu = tk.Menu(
            menu_bar,
            tearoff=False,
        )
        search_menu.add_command(
            label="Start Search",
            command=self.start_search,
        )
        search_menu.add_command(
            label="Stop Search",
            command=self.stop_search,
        )
        search_menu.add_separator()
        search_menu.add_command(
            label="Clear Results",
            command=self._clear_result_tables,
        )

        menu_bar.add_cascade(
            label="Search",
            menu=search_menu,
        )

        help_menu = tk.Menu(
            menu_bar,
            tearoff=False,
        )
        help_menu.add_command(
            label="GitHub Profile",
            command=self.open_github,
        )
        help_menu.add_separator()
        help_menu.add_command(
            label=f"About {APP_NAME}",
            command=self.show_about_dialog,
        )

        menu_bar.add_cascade(
            label="Help",
            menu=help_menu,
        )

        self.root.config(menu=menu_bar)

    def _build_gui(self) -> None:
        """Create all application controls."""

        self._build_title_section()
        self._build_input_section()
        self._build_action_section()
        self._build_progress_section()
        self._build_results_tabs()
        self._build_status_bar()

    def _build_title_section(self) -> None:
        """Create the application title and branding."""

        title_frame = ttk.Frame(
            self.root,
            padding=(15, 10, 15, 8),
        )
        title_frame.pack(fill="x")

        content_frame = ttk.Frame(title_frame)
        content_frame.pack(anchor="w")

        self.logo_image = None

        logo_path = resource_path(
            r"assets\sql_intelligence_explorer_logo.png"
        )

        if logo_path.exists():
            try:
                full_logo = tk.PhotoImage(
                    file=str(logo_path)
                )

                # Shrink the large logo for the application header.
                self.logo_image = full_logo.subsample(
                    12,
                    12,
                )

                ttk.Label(
                    content_frame,
                    image=self.logo_image,
                ).pack(
                    side="left",
                    padx=(0, 14),
                )

            except tk.TclError:
                self.logo_image = None

        text_frame = ttk.Frame(content_frame)
        text_frame.pack(
            side="left",
            anchor="w",
        )

        ttk.Label(
            text_frame,
            text=APP_NAME,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            text_frame,
            text="Enterprise Search Platform",
            font=("Segoe UI", 11),
        ).pack(anchor="w")

        ttk.Label(
            text_frame,
            text="Search. Understand. Optimize.",
            font=("Segoe UI", 10, "italic"),
        ).pack(
            anchor="w",
            pady=(3, 4),
        )

        ttk.Label(
            text_frame,
            text=(
                f"Version {APP_VERSION}  |  "
                f"Designed & Developed by {APP_AUTHOR}"
            ),
            font=("Segoe UI", 9),
        ).pack(anchor="w")
        
    def _build_input_section(self) -> None:
        """Create project-path, search-term, and search-option controls."""

        input_frame = ttk.LabelFrame(
            self.root,
            text="Search Inputs",
            padding=12,
        )
        input_frame.pack(
            fill="x",
            padx=12,
            pady=(6, 6),
        )

        ttk.Label(
            input_frame,
            text="Project folders — enter one full path per line:",
        ).grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
        )

        ttk.Label(
            input_frame,
            text="Search terms — enter one term per line:",
        ).grid(
            row=0,
            column=3,
            columnspan=3,
            sticky="w",
            padx=(16, 0),
        )

        self.project_paths_text = tk.Text(
            input_frame,
            height=8,
            wrap="none",
        )
        self.project_paths_text.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="nsew",
            pady=(5, 8),
        )

        self.search_terms_text = tk.Text(
            input_frame,
            height=8,
            wrap="none",
        )
        self.search_terms_text.grid(
            row=1,
            column=3,
            columnspan=3,
            sticky="nsew",
            padx=(16, 0),
            pady=(5, 8),
        )

        ttk.Button(
            input_frame,
            text="Remove Duplicates",
            command=self.remove_duplicate_project_paths,
        ).grid(
            row=2,
            column=0,
            sticky="w",
        )

        ttk.Button(
            input_frame,
            text="Clear Paths",
            command=self.clear_project_paths,
        ).grid(
            row=2,
            column=1,
            sticky="w",
            padx=(8, 0),
        )
        ttk.Button(
            input_frame,
            text="Load Search Terms",
            command=self.load_search_terms,
        ).grid(
            row=2,
            column=3,
            sticky="w",
            padx=(16, 0),
        )

        ttk.Button(
            input_frame,
            text="Remove Duplicates",
            command=self.remove_duplicate_search_terms,
        ).grid(
            row=2,
            column=4,
            sticky="w",
            padx=(8, 0),
        )

        ttk.Button(
            input_frame,
            text="Clear Terms",
            command=self.clear_search_terms,
        ).grid(
            row=2,
            column=5,
            sticky="w",
            padx=(8, 0),
        )

        ttk.Label(
            input_frame,
            text="Relative folder to search:",
        ).grid(
            row=3,
            column=0,
            sticky="w",
            pady=(14, 4),
        )

        ttk.Entry(
            input_frame,
            textvariable=self.relative_folder_var,
        ).grid(
            row=3,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=(8, 0),
            pady=(14, 4),
        )

        ttk.Button(
            input_frame,
            text="Browse from Sample Project",
            command=self.browse_relative_folder,
        ).grid(
            row=3,
            column=3,
            sticky="w",
            padx=(16, 0),
            pady=(14, 4),
        )

        ttk.Label(
            input_frame,
            text=(
                r"Examples: Documentation | Documentation\SQL | "
                r"Documentation\Database\Queries"
            ),
        ).grid(
            row=4,
            column=0,
            columnspan=6,
            sticky="w",
            pady=(2, 8),
        )

        options_frame = ttk.Frame(input_frame)
        options_frame.grid(
            row=5,
            column=0,
            columnspan=6,
            sticky="w",
            pady=(4, 0),
        )

        ttk.Label(
            options_frame,
            text="Search logic:",
        ).pack(side="left")

        ttk.Radiobutton(
            options_frame,
            text="Match ANY term",
            value="ANY",
            variable=self.search_logic_var,
        ).pack(
            side="left",
            padx=(8, 0),
        )

        ttk.Radiobutton(
            options_frame,
            text="Match ALL terms in the same file",
            value="ALL",
            variable=self.search_logic_var,
        ).pack(
            side="left",
            padx=(12, 0),
        )

        ttk.Checkbutton(
            options_frame,
            text="Whole field or word only",
            variable=self.whole_word_var,
        ).pack(
            side="left",
            padx=(20, 0),
        )

        ttk.Checkbutton(
            options_frame,
            text="Case sensitive",
            variable=self.case_sensitive_var,
        ).pack(
            side="left",
            padx=(12, 0),
        )

        for column in range(6):
            input_frame.columnconfigure(
                column,
                weight=1,
            )

    def _build_action_section(self) -> None:
        """Create Start, Stop, and Export buttons."""

        action_frame = ttk.Frame(
            self.root,
            padding=(12, 0),
        )
        action_frame.pack(fill="x")

        self.start_button = ttk.Button(
            action_frame,
            text="Start Search",
            command=self.start_search,
        )
        self.start_button.pack(side="left")

        self.stop_button = ttk.Button(
            action_frame,
            text="Stop",
            command=self.stop_search,
            state="disabled",
        )
        self.stop_button.pack(
            side="left",
            padx=(8, 0),
        )

        self.export_button = ttk.Button(
            action_frame,
            text="Export CSV Reports",
            command=self.export_results,
            state="disabled",
        )
        self.export_button.pack(
            side="left",
            padx=(8, 0),
        )

        ttk.Button(
            action_frame,
            text="Save Settings",
            command=self.save_current_settings,
        ).pack(
            side="left",
            padx=(8, 0),
        )

    def _build_progress_section(self) -> None:
        """Create progress text and progress bar."""

        progress_frame = ttk.LabelFrame(
            self.root,
            text="Search Progress",
            padding=(12, 7),
        )
        progress_frame.pack(
            fill="x",
            padx=12,
            pady=(7, 0),
        )

        ttk.Label(
            progress_frame,
            textvariable=self.progress_text_var,
        ).pack(
            anchor="w",
            pady=(0, 5),
        )

        self.progress_bar = ttk.Progressbar(
            progress_frame,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            value=0,
        )
        self.progress_bar.pack(fill="x")

    def _build_results_tabs(self) -> None:
        """Create Detailed Matches, Project Audit, and Term Summary tabs."""

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12,
        )

        self.matches_tab = ttk.Frame(self.notebook)
        self.audit_tab = ttk.Frame(self.notebook)
        self.term_summary_tab = ttk.Frame(self.notebook)

        self.notebook.add(
            self.matches_tab,
            text="Detailed Matches",
        )
        self.notebook.add(
            self.audit_tab,
            text="Project Audit",
        )
        self.notebook.add(
            self.term_summary_tab,
            text="Search-Term Summary",
        )

        self._build_matches_table()
        self._build_audit_table()
        self._build_term_summary_table()

    def _build_matches_table(self) -> None:
        """Create the detailed matching-lines table."""

        columns = (
            "project",
            "logic",
            "file",
            "term",
            "line",
            "sql_text",
            "full_path",
        )

        self.matches_tree = ttk.Treeview(
            self.matches_tab,
            columns=columns,
            show="headings",
        )

        headings = {
            "project": "Project Folder",
            "logic": "Logic",
            "file": "SQL File",
            "term": "Search Term",
            "line": "Line",
            "sql_text": "Matching SQL",
            "full_path": "Full SQL Path",
        }

        widths = {
            "project": 260,
            "logic": 65,
            "file": 180,
            "term": 180,
            "line": 65,
            "sql_text": 400,
            "full_path": 450,
        }

        for column in columns:
            self.matches_tree.heading(
                column,
                text=headings[column],
            )
            self.matches_tree.column(
                column,
                width=widths[column],
                anchor="w",
            )

        self._place_tree_with_scrollbars(
            self.matches_tab,
            self.matches_tree,
        )

        self.matches_tree.bind(
            "<Double-1>",
            self.open_selected_sql_file,
        )

    def _build_audit_table(self) -> None:
        """Create the project-level audit table."""

        columns = (
            "project",
            "relative",
            "target",
            "logic",
            "files",
            "qualified",
            "matches",
            "errors",
            "status",
            "message",
        )

        self.audit_tree = ttk.Treeview(
            self.audit_tab,
            columns=columns,
            show="headings",
        )

        headings = {
            "project": "Project Folder",
            "relative": "Relative Folder",
            "target": "Target Folder",
            "logic": "Logic",
            "files": "Files Scanned",
            "qualified": "Files Qualified",
            "matches": "Qualified Matches",
            "errors": "File Errors",
            "status": "Status",
            "message": "Error Message",
        }

        widths = {
            "project": 250,
            "relative": 170,
            "target": 350,
            "logic": 60,
            "files": 95,
            "qualified": 100,
            "matches": 110,
            "errors": 85,
            "status": 230,
            "message": 430,
        }

        for column in columns:
            self.audit_tree.heading(
                column,
                text=headings[column],
            )
            self.audit_tree.column(
                column,
                width=widths[column],
                anchor="w",
            )

        self._place_tree_with_scrollbars(
            self.audit_tab,
            self.audit_tree,
        )

    def _build_term_summary_table(self) -> None:
        """Create the overall search-term summary table."""

        columns = (
            "term",
            "projects",
            "files",
            "occurrences",
            "status",
        )

        self.term_summary_tree = ttk.Treeview(
            self.term_summary_tab,
            columns=columns,
            show="headings",
        )

        headings = {
            "term": "Search Term",
            "projects": "Projects Containing Term",
            "files": "Files Containing Term",
            "occurrences": "Total Occurrences",
            "status": "Status",
        }

        widths = {
            "term": 300,
            "projects": 190,
            "files": 170,
            "occurrences": 150,
            "status": 120,
        }

        for column in columns:
            self.term_summary_tree.heading(
                column,
                text=headings[column],
            )
            self.term_summary_tree.column(
                column,
                width=widths[column],
                anchor="w",
            )

        self._place_tree_with_scrollbars(
            self.term_summary_tab,
            self.term_summary_tree,
        )

    def _place_tree_with_scrollbars(
        self,
        parent: ttk.Frame,
        tree: ttk.Treeview,
    ) -> None:
        """Add horizontal and vertical scrollbars to a results table."""

        vertical_scroll = ttk.Scrollbar(
            parent,
            orient="vertical",
            command=tree.yview,
        )
        horizontal_scroll = ttk.Scrollbar(
            parent,
            orient="horizontal",
            command=tree.xview,
        )

        tree.configure(
            yscrollcommand=vertical_scroll.set,
            xscrollcommand=horizontal_scroll.set,
        )

        tree.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        vertical_scroll.grid(
            row=0,
            column=1,
            sticky="ns",
        )
        horizontal_scroll.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

    def _build_status_bar(self) -> None:
        """Create the bottom status bar."""

        status_frame = ttk.Frame(
            self.root,
            padding=(12, 0, 12, 10),
        )
        status_frame.pack(fill="x")

        ttk.Separator(
            status_frame,
            orient="horizontal",
        ).pack(
            fill="x",
            pady=(0, 5),
        )

        ttk.Label(
            status_frame,
            textvariable=self.status_var,
        ).pack(
            side="left",
            fill="x",
            expand=True,
        )

    def _restore_saved_text(self) -> None:
        """Restore saved project paths and search terms into the GUI."""

        self.project_paths_text.delete(
            "1.0",
            "end",
        )
        self.project_paths_text.insert(
            "1.0",
            "\n".join(self.settings.project_paths),
        )

        self.search_terms_text.delete(
            "1.0",
            "end",
        )
        self.search_terms_text.insert(
            "1.0",
            "\n".join(self.settings.search_terms),
        )

    def _configure_window_close(self) -> None:
        """Save settings before the application closes."""

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application,
        )
    
    
    def load_search_terms(self) -> None:
        """Load search terms from a TXT or CSV file."""

        file_path = filedialog.askopenfilename(
            title="Load Search Terms",
            filetypes=[
                ("Text and CSV files", "*.txt *.csv"),
                ("All files", "*.*"),
            ],
        )

        if not file_path:
            return

        try:
            content = Path(file_path).read_text(
                encoding="utf-8",
                errors="ignore",
            )
        except OSError as error:
            messagebox.showerror(
                "Could Not Read File",
                str(error),
            )
            return

        self.search_terms_text.delete(
            "1.0",
            "end",
        )
        self.search_terms_text.insert(
            "1.0",
            content,
        )

    def remove_duplicate_project_paths(self) -> None:
        """Remove duplicate and blank project paths."""

        paths = clean_project_paths(
            self.project_paths_text.get(
                "1.0",
                "end",
            )
        )

        self.project_paths_text.delete(
            "1.0",
            "end",
        )
        self.project_paths_text.insert(
            "1.0",
            "\n".join(paths),
        )

        self.status_var.set(
            f"Project paths cleaned. Unique paths: {len(paths)}."
        )

    def remove_duplicate_search_terms(self) -> None:
        """Remove duplicate and blank search terms."""

        terms = clean_search_terms(
            self.search_terms_text.get(
                "1.0",
                "end",
            )
        )

        self.search_terms_text.delete(
            "1.0",
            "end",
        )
        self.search_terms_text.insert(
            "1.0",
            "\n".join(terms),
        )

        self.status_var.set(
            f"Search terms cleaned. Unique terms: {len(terms)}."
        )

    def clear_project_paths(self) -> None:
        """Clear the project-path input."""

        self.project_paths_text.delete(
            "1.0",
            "end",
        )

    def clear_search_terms(self) -> None:
        """Clear the search-term input."""

        self.search_terms_text.delete(
            "1.0",
            "end",
        )

    def browse_relative_folder(self) -> None:
        """
        Select a folder inside the first project and derive its relative path.
        """

        project_paths = clean_project_paths(
            self.project_paths_text.get(
                "1.0",
                "end",
            )
        )

        if not project_paths:
            messagebox.showwarning(
                "Missing Project Path",
                "Enter at least one project path first.",
            )
            return

        sample_project = Path(project_paths[0])

        if (
            not sample_project.exists()
            or not sample_project.is_dir()
        ):
            messagebox.showerror(
                "Sample Project Unavailable",
                (
                    "The first project folder does not exist "
                    "or cannot be accessed:\n\n"
                    f"{sample_project}"
                ),
            )
            return

        selected_folder = filedialog.askdirectory(
            title="Select a Folder Inside the Sample Project",
            initialdir=str(sample_project),
        )

        if not selected_folder:
            return

        selected_path = Path(selected_folder)

        try:
            relative_path = selected_path.relative_to(
                sample_project
            )
        except ValueError:
            messagebox.showerror(
                "Folder Outside Project",
                "Select a folder located inside the sample project.",
            )
            return

        if str(relative_path) == ".":
            messagebox.showwarning(
                "Select a Subfolder",
                "Select a folder inside the project folder.",
            )
            return

        self.relative_folder_var.set(
            str(relative_path)
        )

    def start_search(self) -> None:
        """Validate inputs and begin the search in a background thread."""

        project_paths = clean_project_paths(
            self.project_paths_text.get(
                "1.0",
                "end",
            )
        )
        search_terms = clean_search_terms(
            self.search_terms_text.get(
                "1.0",
                "end",
            )
        )
        relative_folder = (
            self.relative_folder_var.get().strip()
        )

        if not project_paths:
            messagebox.showwarning(
                "Missing Project Paths",
                "Enter at least one project folder path.",
            )
            return

        if not search_terms:
            messagebox.showwarning(
                "Missing Search Terms",
                "Enter at least one search term.",
            )
            return

        try:
            clean_relative_folder(
                relative_folder
            )
        except ValueError as error:
            messagebox.showwarning(
                "Invalid Relative Folder",
                str(error),
            )
            return

        self.stop_requested = False
        self.search_results = []
        self.total_projects_for_search = len(project_paths)
        self.search_started_at = time.perf_counter()

        self._clear_result_tables()

        self.progress_bar.configure(
            maximum=self.total_projects_for_search,
            value=0,
        )
        self.progress_text_var.set(
            f"Preparing to scan {self.total_projects_for_search} projects..."
        )

        self.start_button.config(
            state="disabled"
        )
        self.stop_button.config(
            state="normal"
        )
        self.export_button.config(
            state="disabled"
        )

        self.save_current_settings(
            show_confirmation=False
        )

        search_thread = threading.Thread(
            target=self._run_search,
            args=(
                project_paths,
                relative_folder,
                search_terms,
            ),
            daemon=True,
        )
        search_thread.start()

    def _run_search(
        self,
        project_paths: list[str],
        relative_folder: str,
        search_terms: list[str],
    ) -> None:
        """Run the search engine outside the main Tkinter thread."""

        try:
            results = scan_projects(
                project_paths=project_paths,
                relative_folder=relative_folder,
                search_terms=search_terms,
                search_logic=self.search_logic_var.get(),
                case_sensitive=self.case_sensitive_var.get(),
                whole_word=self.whole_word_var.get(),
                progress_callback=self._progress_callback,
                cancel_check=self._cancel_check,
            )

        except Exception as error:
            self.root.after(
                0,
                lambda current_error=error: self._search_failed(
                    current_error
                ),
            )
            return

        self.search_results = results

        self.root.after(
            0,
            self._display_search_results,
        )

    def _progress_callback(
        self,
        current: int,
        total: int,
        project_path: str,
    ) -> None:
        """Update project progress safely from the background thread."""

        project_name = Path(project_path).name

        def update_progress() -> None:
            self.progress_bar.configure(
                maximum=total,
                value=current,
            )

            self.progress_text_var.set(
                f"Project {current} of {total}: {project_name}"
            )

            self.status_var.set(
                f"Searching: {project_path}"
            )

        self.root.after(
            0,
            update_progress,
        )

    def _cancel_check(self) -> bool:
        """Return True when the user clicked Stop."""

        return self.stop_requested

    def stop_search(self) -> None:
        """Request that the running search stop."""

        self.stop_requested = True

        self.status_var.set(
            "Stopping after the current SQL file..."
        )
        self.progress_text_var.set(
            "Stop requested. Finishing the current SQL file..."
        )

    def _search_failed(
        self,
        error: Exception,
    ) -> None:
        """Restore the GUI after an unexpected search error."""

        self.start_button.config(
            state="normal"
        )
        self.stop_button.config(
            state="disabled"
        )
        self.export_button.config(
            state="disabled"
        )

        self.progress_text_var.set(
            "Search failed."
        )
        self.status_var.set(
            "Search failed."
        )

        messagebox.showerror(
            "Search Error",
            str(error),
        )

    def _display_search_results(self) -> None:
        """Populate result tables after the search completes."""

        self._populate_matches_table()
        self._populate_audit_table()
        self._populate_term_summary_table()

        self.start_button.config(
            state="normal"
        )
        self.stop_button.config(
            state="disabled"
        )
        self.export_button.config(
            state="normal"
        )

        projects_processed = len(
            self.search_results
        )
        files_scanned = sum(
            result.files_scanned
            for result in self.search_results
        )
        qualified_matches = sum(
            result.total_matches
            for result in self.search_results
        )
        elapsed_seconds = 0.0

        if self.search_started_at is not None:
            elapsed_seconds = (
                time.perf_counter()
                - self.search_started_at
            )

        self.progress_bar.configure(
            maximum=max(
                self.total_projects_for_search,
                1,
            ),
            value=projects_processed,
        )

        prefix = (
            "Search stopped"
            if self.stop_requested
            else "Search complete"
        )

        self.progress_text_var.set(
            (
                f"{prefix}: {projects_processed} projects, "
                f"{files_scanned} SQL files, "
                f"{qualified_matches} qualified matches."
            )
        )

        self.status_var.set(
            (
                f"{prefix} — "
                f"{projects_processed} project(s), "
                f"{files_scanned} SQL file(s), "
                f"{qualified_matches} match(es)"
                f"in {elapsed_seconds:.2f} seconds"
            )
        )
        self.search_started_at = None

    def _clear_result_tables(self) -> None:
        """Remove previous results from every table."""

        for tree in (
            self.matches_tree,
            self.audit_tree,
            self.term_summary_tree,
        ):
            tree.delete(
                *tree.get_children()
            )

    def _populate_matches_table(self) -> None:
        """Show matches from files satisfying ANY or ALL logic."""

        for project_result in self.search_results:
            for file_result in project_result.files_with_matches:
                for match in file_result.matches:
                    row = (
                        project_result.project_path,
                        project_result.search_logic,
                        file_result.file_name,
                        match.search_term,
                        match.line_number,
                        match.line_text,
                        file_result.file_path,
                    )

                    self.matches_tree.insert(
                        "",
                        "end",
                        values=row,
                    )

    def _populate_audit_table(self) -> None:
        """Show one audit row for every project."""

        for project_result in self.search_results:
            row = (
                project_result.project_path,
                project_result.relative_folder,
                project_result.target_folder,
                project_result.search_logic,
                project_result.files_scanned,
                len(project_result.files_with_matches),
                project_result.total_matches,
                len(project_result.files_with_errors),
                project_result.status,
                project_result.error_message,
            )

            self.audit_tree.insert(
                "",
                "end",
                values=row,
            )

    def _populate_term_summary_table(self) -> None:
        """Calculate and display the overall search-term summary."""

        term_projects: dict[str, set[str]] = defaultdict(set)
        term_files: dict[str, set[str]] = defaultdict(set)
        term_occurrences: dict[str, int] = defaultdict(int)

        ordered_terms: list[str] = []
        seen_terms: set[str] = set()

        for project_result in self.search_results:
            for search_term in project_result.search_terms:
                comparison_key = search_term.casefold()

                if comparison_key not in seen_terms:
                    seen_terms.add(comparison_key)
                    ordered_terms.append(search_term)

            readable_files = (
                project_result.files_with_matches
                + project_result.files_without_matches
            )

            for file_result in readable_files:
                for match in file_result.matches:
                    key = match.search_term.casefold()

                    term_projects[key].add(
                        project_result.project_path
                    )
                    term_files[key].add(
                        file_result.file_path
                    )
                    term_occurrences[key] += 1

        for search_term in ordered_terms:
            key = search_term.casefold()
            occurrence_count = term_occurrences[key]

            status = (
                "Found"
                if occurrence_count > 0
                else "Not Found"
            )

            row = (
                search_term,
                len(term_projects[key]),
                len(term_files[key]),
                occurrence_count,
                status,
            )

            self.term_summary_tree.insert(
                "",
                "end",
                values=row,
            )

    def open_selected_sql_file(
        self,
        _event=None,
    ) -> None:
        """Open the selected SQL file using the Windows default application."""

        selection = self.matches_tree.selection()

        if not selection:
            return

        values = self.matches_tree.item(
            selection[0],
            "values",
        )

        if not values:
            return

        file_path = Path(values[6])

        if not file_path.exists():
            messagebox.showerror(
                "File Not Found",
                f"The SQL file no longer exists:\n{file_path}",
            )
            return

        try:
            if os.name == "nt":
                os.startfile(file_path)
            else:
                messagebox.showinfo(
                    "SQL File",
                    str(file_path),
                )

        except OSError as error:
            messagebox.showerror(
                "Could Not Open File",
                str(error),
            )

    def export_results(self) -> None:
        """Export the current results to three CSV reports."""

        if not self.search_results:
            messagebox.showwarning(
                "No Results",
                "Run a search before exporting.",
            )
            return

        output_folder = filedialog.askdirectory(
            title="Choose an Output Folder",
            initialdir=str(
                Path.cwd() / OUTPUT_FOLDER_NAME
            ),
        )

        if not output_folder:
            return

        try:
            created_files = export_all_results(
                results=self.search_results,
                output_folder=output_folder,
            )

        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Export Failed",
                str(error),
            )
            return

        file_list = "\n".join(
            str(path)
            for path in created_files.values()
        )

        messagebox.showinfo(
            "Export Complete",
            f"Created the following reports:\n\n{file_list}",
        )

    def open_output_folder(self) -> None:
        """Open the default Output folder."""

        output_folder = (
            Path.cwd() / OUTPUT_FOLDER_NAME
        )
        output_folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            if os.name == "nt":
                os.startfile(output_folder)
            else:
                messagebox.showinfo(
                    "Output Folder",
                    str(output_folder),
                )
        except OSError as error:
            messagebox.showerror(
                "Could Not Open Folder",
                str(error),
            )

    def _collect_current_settings(self) -> AppSettings:
        """Create an AppSettings object from the current GUI values."""

        return AppSettings(
            project_paths=clean_project_paths(
                self.project_paths_text.get(
                    "1.0",
                    "end",
                )
            ),
            search_terms=clean_search_terms(
                self.search_terms_text.get(
                    "1.0",
                    "end",
                )
            ),
            relative_folder=self.relative_folder_var.get().strip(),
            search_logic=self.search_logic_var.get(),
            whole_word=self.whole_word_var.get(),
            case_sensitive=self.case_sensitive_var.get(),
            window_geometry=self.root.geometry(),
        )

    def save_current_settings(
        self,
        show_confirmation: bool = True,
    ) -> None:
        """Save the current paths, terms, options, and window size."""

        try:
            self.settings = self._collect_current_settings()
            settings_path = save_settings(
                self.settings
            )
        except OSError as error:
            messagebox.showerror(
                "Settings Could Not Be Saved",
                str(error),
            )
            return

        if show_confirmation:
            messagebox.showinfo(
                "Settings Saved",
                f"Settings were saved to:\n\n{settings_path}",
            )

    def reset_saved_settings(self) -> None:
        """Reset saved settings and update the current GUI."""

        confirmed = messagebox.askyesno(
            "Reset Settings",
            (
                "Reset all saved project paths, search terms, "
                "and options to their defaults?"
            ),
        )

        if not confirmed:
            return

        self.settings = reset_settings()

        self.relative_folder_var.set(
            self.settings.relative_folder
        )
        self.search_logic_var.set(
            self.settings.search_logic
        )
        self.whole_word_var.set(
            self.settings.whole_word
        )
        self.case_sensitive_var.set(
            self.settings.case_sensitive
        )

        self._restore_saved_text()

        self.status_var.set(
            "Saved settings were reset to defaults."
        )

    def open_github(self) -> None:
        """Open the developer's GitHub profile."""

        webbrowser.open(GITHUB_URL)

    def show_about_dialog(self) -> None:
        """Display application, version, author, and technology information."""

        about_window = tk.Toplevel(self.root)
        try:
            icon_path = resource_path(
            r"assets\sql_intelligence_explorer_icon.ico"
            )
            about_window.iconbitmap(str(icon_path))
        except Exception:
            pass
        about_window.title(f"About {APP_NAME}")
        about_window.resizable(False, False)
        about_window.transient(self.root)
        about_window.grab_set()

        container = ttk.Frame(
            about_window,
            padding=25,
        )
        container.pack(
            fill="both",
            expand=True,
        )

        # ---------------------------------------------
        # Logo
        # ---------------------------------------------

        self.about_logo_image = None

        logo_path = resource_path(
            r"assets\sql_intelligence_explorer_logo.png"
        )

        if logo_path.exists():
            try:
                full_logo = tk.PhotoImage(
                    file=str(logo_path)
                )

                self.about_logo_image = full_logo.subsample(
                    8,
                    8,
                )

                ttk.Label(
                    container,
                    image=self.about_logo_image,
                ).pack(
                    pady=(0, 12),
                )

            except tk.TclError:
                self.about_logo_image = None

        # ---------------------------------------------
        # Product identity
        # ---------------------------------------------

        ttk.Label(
            container,
            text=APP_NAME,
            font=("Segoe UI", 17, "bold"),
        ).pack()

        ttk.Label(
            container,
            text="Enterprise Search Platform",
            font=("Segoe UI", 10),
        ).pack(
            pady=(3, 0),
        )

        ttk.Label(
            container,
            text="Search. Understand. Optimize.",
            font=("Segoe UI", 10, "italic"),
        ).pack(
            pady=(3, 8),
        )

        ttk.Label(
            container,
            text=f"Version {APP_VERSION}",
            font=("Segoe UI", 10, "bold"),
        ).pack()

        ttk.Separator(
            container,
            orient="horizontal",
        ).pack(
            fill="x",
            pady=16,
        )

        # ---------------------------------------------
        # Technology information
        # ---------------------------------------------

        technology_frame = ttk.Frame(container)
        technology_frame.pack()

        ttk.Label(
            technology_frame,
            text="Built with Python 3.10 and Tkinter",
            font=("Segoe UI", 9),
        ).pack()

        ttk.Label(
            technology_frame,
            text="Windows Desktop Application",
            font=("Segoe UI", 9),
        ).pack(
            pady=(2, 0),
        )

        ttk.Separator(
            container,
            orient="horizontal",
        ).pack(
            fill="x",
            pady=16,
        )

        # ---------------------------------------------
        # Author information
        # ---------------------------------------------

        ttk.Label(
            container,
            text="Designed & Developed by",
            font=("Segoe UI", 9),
        ).pack()

        ttk.Label(
            container,
            text=APP_AUTHOR,
            font=("Segoe UI", 13, "bold"),
        ).pack(
            pady=(3, 2),
        )

        ttk.Label(
            container,
            text="Analytics | Python | AI",
            font=("Segoe UI", 9),
        ).pack()

        ttk.Label(
            container,
            text=f"github.com/{GITHUB_USERNAME}",
            font=("Segoe UI", 9),
        ).pack(
            pady=(12, 4),
        )

        ttk.Label(
            container,
            text=f"© 2026 {APP_AUTHOR}",
            font=("Segoe UI", 9),
        ).pack(
            pady=(4, 16),
        )

        # ---------------------------------------------
        # Buttons
        # ---------------------------------------------

        button_frame = ttk.Frame(container)
        button_frame.pack(fill="x")

        ttk.Button(
            button_frame,
            text="Open GitHub",
            command=self.open_github,
        ).pack(
            side="left",
        )

        ttk.Button(
            button_frame,
            text="Close",
            command=about_window.destroy,
        ).pack(
            side="right",
        )

        about_window.update_idletasks()

        x_position = (
            self.root.winfo_x()
            + (
                self.root.winfo_width()
                - about_window.winfo_width()
            )
            // 2
        )

        y_position = (
            self.root.winfo_y()
            + (
                self.root.winfo_height()
                - about_window.winfo_height()
            )
            // 2
        )

        about_window.geometry(
            f"+{x_position}+{y_position}"
        )
        
    def close_application(self) -> None:
        """Save settings and close the application."""

        try:
            self.settings = self._collect_current_settings()
            save_settings(self.settings)
        except OSError:
            pass

        self.root.destroy()
