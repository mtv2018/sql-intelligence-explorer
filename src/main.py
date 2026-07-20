from __future__ import annotations

import tkinter as tk

from src.gui import SQLIntelligenceExplorerApp
from src.splash import show_splash


def main() -> None:
    """Start SQL Intelligence Explorer."""

    root = tk.Tk()

    # Hide the main window while the splash screen appears.
    root.withdraw()

    SQLIntelligenceExplorerApp(root)

    show_splash(
        root=root,
        duration_ms=1800,
    )

    root.mainloop()


if __name__ == "__main__":
    main()