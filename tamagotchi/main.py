"""Application entry point."""

from __future__ import annotations

import tkinter as tk

from tamagotchi import config
from tamagotchi.ui.main_window import MainWindow


def handle_close(root: tk.Tk) -> None:
    """Persist game state and close."""
    for child in root.winfo_children():
        save_game = getattr(child, "save_game", None)
        if callable(save_game):
            save_game()
    root.destroy()


def main() -> None:
    config.ensure_runtime_dirs()
    has_save = config.SAVE_FILE.exists()

    root = tk.Tk()
    root.title(config.WINDOW_TITLE)
    root.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")
    root.resizable(False, False)
    root.protocol("WM_DELETE_WINDOW", lambda: handle_close(root))

    MainWindow(root, has_save=has_save).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
