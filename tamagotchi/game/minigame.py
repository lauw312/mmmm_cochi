"""Timing mini-game logic."""

from __future__ import annotations

from collections.abc import Callable
import tkinter as tk

from tamagotchi import config


class MiniGame:
    """Popup timing bar game. Clear after three successful hits."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        on_clear: Callable[[], None],
        on_cancel: Callable[[], None] | None = None,
    ) -> None:
        self.master = master
        self.on_clear = on_clear
        self.on_cancel = on_cancel
        self.window = tk.Toplevel(master)
        self.window.title("Play")
        self.window.resizable(False, False)
        self.window.configure(bg="#FFF8F0")
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)

        self.bar_width = 300
        self.bar_height = 28
        self.bar_pos = 0.0
        self.bar_direction = 1
        self.success_count = 0
        self.attempt_count = 0
        self.max_attempts = 5
        self.is_running = True
        self._closed = False

        self.status_var = tk.StringVar(value=self._status_text())
        tk.Label(
            self.window,
            textvariable=self.status_var,
            bg="#FFF8F0",
            fg="#2F2A28",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(pady=(12, 6))

        self.canvas = tk.Canvas(self.window, width=340, height=82, bg="#FFF8F0", highlightthickness=0)
        self.canvas.pack(padx=16)
        self.canvas.bind("<Button-1>", lambda _event: self.judge())
        self.window.bind("<space>", lambda _event: self.judge())
        self.window.bind("<Return>", lambda _event: self.judge())

        controls = tk.Frame(self.window, bg="#FFF8F0")
        controls.pack(pady=(4, 12))
        tk.Button(
            controls,
            text="Hit",
            command=self.judge,
            width=8,
            bg="#FFD0E8",
            activebackground="#FFC0DC",
            fg="#2F2A28",
            relief=tk.GROOVE,
            bd=2,
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left", padx=4)
        tk.Button(
            controls,
            text="Cancel",
            command=self.cancel,
            width=8,
            bg="#F5E7DE",
            activebackground="#EAD8CE",
            fg="#2F2A28",
            relief=tk.GROOVE,
            bd=2,
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left", padx=4)

        self._draw()
        self._tick()

    def judge(self) -> None:
        if not self.is_running:
            return

        self.attempt_count += 1
        start, end = self._success_zone()
        if start <= self.bar_pos <= end:
            self.success_count += 1
            self._flash("#B6F3A8")
            if self.success_count >= config.MINIGAME_ROUNDS:
                self._clear()
                return
        else:
            self._flash("#FFB7B7")

        if self.attempt_count >= self.max_attempts:
            self.status_var.set("Try again next time")
            self.is_running = False
            self.window.after(700, self.cancel)
            return

        self.status_var.set(self._status_text())

    def cancel(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.is_running = False
        if self.on_cancel is not None:
            self.on_cancel()
        self.window.destroy()

    def _clear(self) -> None:
        self.status_var.set("Great!")
        self.is_running = False
        self.window.after(650, self._finish_clear)

    def _finish_clear(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.on_clear()
        self.window.destroy()

    def _tick(self) -> None:
        if not self.is_running:
            return

        self.bar_pos += self.bar_direction * config.MINIGAME_BAR_SPEED
        if self.bar_pos <= 0:
            self.bar_pos = 0
            self.bar_direction = 1
        elif self.bar_pos >= self.bar_width:
            self.bar_pos = self.bar_width
            self.bar_direction = -1

        self._draw()
        self.window.after(30, self._tick)

    def _draw(self) -> None:
        self.canvas.delete("all")
        x = 20
        y = 28
        start, end = self._success_zone()

        self.canvas.create_rectangle(x, y, x + self.bar_width, y + self.bar_height, fill="#FFD3D3", outline="#2F2A28")
        self.canvas.create_rectangle(x + start, y, x + end, y + self.bar_height, fill="#79D979", outline="")
        self.canvas.create_rectangle(
            x + self.bar_pos - 3,
            y - 8,
            x + self.bar_pos + 3,
            y + self.bar_height + 8,
            fill="#2F2A28",
            outline="",
        )
        self.canvas.create_text(
            x + self.bar_width // 2,
            y + self.bar_height + 24,
            text="Click, Space, or Enter",
            fill="#6D625D",
            font=("TkDefaultFont", 9),
        )

    def _flash(self, color: str) -> None:
        self.canvas.configure(bg=color)
        self.window.after(120, lambda: self.canvas.configure(bg="#FFF8F0"))

    def _success_zone(self) -> tuple[float, float]:
        zone_width = self.bar_width * config.MINIGAME_SUCCESS_ZONE
        start = (self.bar_width - zone_width) / 2
        return start, start + zone_width

    def _status_text(self) -> str:
        return f"Success {self.success_count}/{config.MINIGAME_ROUNDS}  Attempts {self.attempt_count}/{self.max_attempts}"
