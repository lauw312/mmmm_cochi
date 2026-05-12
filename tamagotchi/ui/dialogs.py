"""Dialog windows and selection popups."""

from __future__ import annotations

from collections.abc import Callable
import tkinter as tk

from tamagotchi.ui.character import PIXEL_BUTTON_OPTIONS


def show_feed_popup(master: tk.Misc, *, on_select: Callable[[str], None]) -> None:
    """Open a small modal food selector."""
    window = tk.Toplevel(master)
    window.title("Feed")
    window.resizable(False, False)
    window.configure(bg="#FFF8F0")
    window.transient(master.winfo_toplevel())
    window.grab_set()

    tk.Label(
        window,
        text="Choose food",
        bg="#FFF8F0",
        fg="#2F2A28",
        font=("TkDefaultFont", 11, "bold"),
    ).pack(padx=18, pady=(14, 8))

    row = tk.Frame(window, bg="#FFF8F0")
    row.pack(padx=14, pady=(0, 14))

    def choose(food_type: str) -> None:
        window.grab_release()
        window.destroy()
        on_select(food_type)

    tk.Button(row, text="Meat", command=lambda: choose("meat"), width=8, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=4)
    tk.Button(row, text="Cookie", command=lambda: choose("cookie"), width=8, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=4)
    tk.Button(row, text="Cancel", command=window.destroy, width=8, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=4)


def show_game_over(master: tk.Misc, *, on_restart: Callable[[], None]) -> None:
    """Show game-over dialog after runaway."""
    window = tk.Toplevel(master)
    window.title("Game Over")
    window.resizable(False, False)
    window.configure(bg="#FFF8F0")
    window.transient(master.winfo_toplevel())
    window.grab_set()

    tk.Label(
        window,
        text="Your pet ran away.",
        bg="#FFF8F0",
        fg="#2F2A28",
        font=("TkDefaultFont", 12, "bold"),
    ).pack(padx=22, pady=(18, 8))

    def restart() -> None:
        window.grab_release()
        window.destroy()
        on_restart()

    tk.Button(window, text="Restart", command=restart, width=10, **PIXEL_BUTTON_OPTIONS).pack(pady=(0, 18))
