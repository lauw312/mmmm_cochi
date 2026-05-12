"""Stats HUD widgets."""

from __future__ import annotations

import tkinter as tk

from tamagotchi import config


class StatMeter(tk.Canvas):
    """Compact pixel-style icon and 10-cell meter for one stat."""

    def __init__(self, master: tk.Misc, *, icon: str, fill: str, bg: str = "#FFFFFF") -> None:
        super().__init__(master, width=92, height=30, bg=bg, highlightthickness=0)
        self.icon = icon
        self.fill = fill
        self.bg_color = bg
        self.draw(0)

    def draw(self, value: int) -> None:
        value = max(config.STAT_MIN, min(config.STAT_MAX, int(value)))
        self.delete("all")
        self._draw_icon()
        self.create_rectangle(28, 9, 88, 21, fill="#E6D8CC", outline="#2F2A28", width=1)
        for index in range(config.STAT_MAX):
            x1 = 31 + index * 5
            color = self.fill if index < value else "#F8EEE5"
            self.create_rectangle(x1, 12, x1 + 3, 18, fill=color, outline="")

    def _draw_icon(self) -> None:
        if self.icon == "hunger":
            self.create_rectangle(4, 14, 17, 22, fill="#D86B2A", outline="#2F2A28", width=1)
            self.create_rectangle(13, 9, 25, 16, fill="#F5B45C", outline="#2F2A28", width=1)
            return
        if self.icon == "affection":
            points = (15, 25, 5, 15, 5, 9, 11, 7, 15, 11, 19, 7, 25, 9, 25, 15)
            self.create_polygon(points, fill="#F25F8C", outline="#2F2A28", width=1)
            return
        self.create_oval(5, 5, 25, 25, fill="#FF6B6B", outline="#2F2A28", width=1)
        self.create_rectangle(11, 11, 13, 14, fill="#2F2A28", outline="")
        self.create_rectangle(18, 11, 20, 14, fill="#2F2A28", outline="")
        self.create_line(11, 21, 15, 18, 20, 21, fill="#2F2A28", width=1)
        self.create_text(27, 7, text="!", fill="#C92A2A", font=("TkDefaultFont", 10, "bold"))


class MoodIcon(tk.Canvas):
    """Small mood face icon."""

    def __init__(self, master: tk.Misc, *, bg: str = "#FFFFFF") -> None:
        super().__init__(master, width=28, height=24, bg=bg, highlightthickness=0)
        self.draw("normal")

    def draw(self, mood: str) -> None:
        self.delete("all")
        colors = {
            "happy": "#FFD86B",
            "normal": "#DDE5F0",
            "sad": "#8DC7FF",
            "sick": "#9BE38F",
            "bad": "#FF7A7A",
        }
        fill = colors.get(mood, colors["normal"])
        self.create_oval(5, 3, 23, 21, fill=fill, outline="#2F2A28", width=1)

        if mood == "bad":
            self.create_line(9, 8, 12, 10, fill="#2F2A28", width=1)
            self.create_line(19, 8, 16, 10, fill="#2F2A28", width=1)
            self.create_line(10, 17, 18, 15, fill="#2F2A28", width=1)
            return
        if mood == "sick":
            self.create_line(9, 8, 12, 11, fill="#2F2A28", width=1)
            self.create_line(12, 8, 9, 11, fill="#2F2A28", width=1)
            self.create_line(16, 8, 19, 11, fill="#2F2A28", width=1)
            self.create_line(19, 8, 16, 11, fill="#2F2A28", width=1)
            self.create_line(10, 16, 18, 16, fill="#2F2A28", width=1)
            return

        self.create_rectangle(9, 9, 11, 11, fill="#2F2A28", outline="")
        self.create_rectangle(17, 9, 19, 11, fill="#2F2A28", outline="")
        if mood == "happy":
            self.create_arc(9, 10, 19, 19, start=200, extent=140, style=tk.ARC, outline="#2F2A28", width=1)
        elif mood == "sad":
            self.create_arc(9, 15, 19, 23, start=20, extent=140, style=tk.ARC, outline="#2F2A28", width=1)
        else:
            self.create_line(10, 16, 18, 16, fill="#2F2A28", width=1)
