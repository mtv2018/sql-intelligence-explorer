from __future__ import annotations

import tkinter as tk

from src.resources import resource_path
from src.settings import APP_AUTHOR, APP_NAME, APP_VERSION


def show_splash(
    root: tk.Tk,
    duration_ms: int = 1800,
) -> None:
    """Display the branded splash screen before the main window."""

    splash = tk.Toplevel(root)

    splash.overrideredirect(True)
    splash.configure(background="#07122a")

    image_path = resource_path(
        r"assets\sql_intelligence_explorer_splash.png"
    )

    splash_image: tk.PhotoImage | None = None

    if image_path.exists():
        try:
            splash_image = tk.PhotoImage(
                file=str(image_path)
            )

            image_label = tk.Label(
                splash,
                image=splash_image,
                borderwidth=0,
                background="#07122a",
            )
            image_label.pack()

            # Tkinter must keep a reference to the image.
            splash.image_reference = splash_image

        except tk.TclError:
            splash_image = None

    if splash_image is None:
        fallback_frame = tk.Frame(
            splash,
            background="#07122a",
            padx=70,
            pady=45,
        )
        fallback_frame.pack()

        tk.Label(
            fallback_frame,
            text=APP_NAME,
            foreground="white",
            background="#07122a",
            font=("Segoe UI", 22, "bold"),
        ).pack(pady=(0, 10))

    information_frame = tk.Frame(
        splash,
        background="#07122a",
        padx=20,
        pady=14,
    )
    information_frame.pack(fill="x")

    tk.Label(
        information_frame,
        text=f"{APP_NAME}  •  Version {APP_VERSION}",
        foreground="white",
        background="#07122a",
        font=("Segoe UI", 12, "bold"),
    ).pack()

    tk.Label(
        information_frame,
        text="Search. Understand. Optimize.",
        foreground="#b8c8e8",
        background="#07122a",
        font=("Segoe UI", 10),
    ).pack(pady=(4, 2))

    tk.Label(
        information_frame,
        text=f"Designed and developed by {APP_AUTHOR}",
        foreground="#b8c8e8",
        background="#07122a",
        font=("Segoe UI", 9),
    ).pack()

    splash.update_idletasks()

    width = splash.winfo_width()
    height = splash.winfo_height()

    screen_width = splash.winfo_screenwidth()
    screen_height = splash.winfo_screenheight()

    x_position = (screen_width - width) // 2
    y_position = (screen_height - height) // 2

    splash.geometry(
        f"{width}x{height}+{x_position}+{y_position}"
    )

    splash.attributes("-topmost", True)

    def close_splash() -> None:
        splash.destroy()
        root.deiconify()
        root.lift()
        root.focus_force()

    root.after(
        duration_ms,
        close_splash,
    )