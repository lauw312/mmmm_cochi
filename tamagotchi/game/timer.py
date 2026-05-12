"""Timer and event loop helpers."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
import tkinter as tk

from tamagotchi import config


@dataclass
class TimerEntry:
    name: str
    interval_ms: int
    callback: Callable[[], None]
    repeat: bool = True
    use_debug_scale: bool = True
    after_id: str | None = None
    remaining_seconds: float = 0.0


class TimerManager:
    """Manage tkinter after() timers from one place."""

    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self.timers: dict[str, TimerEntry] = {}
        self.is_paused = False
        self.debug_scale = config.DEBUG_TIME_SCALE

    def register(
        self,
        name: str,
        interval_sec: float,
        callback: Callable[[], None],
        repeat: bool = True,
        use_debug_scale: bool = True,
    ) -> None:
        self.unregister(name)
        interval_ms = self._scaled_ms(interval_sec, use_debug_scale=use_debug_scale)
        entry = TimerEntry(
            name=name,
            interval_ms=interval_ms,
            callback=callback,
            repeat=repeat,
            use_debug_scale=use_debug_scale,
        )
        self.timers[name] = entry
        self._schedule(entry)

    def unregister(self, name: str) -> None:
        entry = self.timers.pop(name, None)
        if entry is not None and entry.after_id is not None:
            try:
                self.root.after_cancel(entry.after_id)
            except tk.TclError:
                pass

    def pause_all(self) -> None:
        self.is_paused = True

    def resume_all(self) -> None:
        self.is_paused = False

    def cancel_all(self) -> None:
        for name in list(self.timers):
            self.unregister(name)

    def to_dict(self) -> dict[str, Any]:
        return {
            name: {
                "interval_ms": entry.interval_ms,
                "repeat": entry.repeat,
            }
            for name, entry in self.timers.items()
        }

    def restore_intervals(self, data: dict[str, Any]) -> None:
        for name, raw in data.items():
            if name in self.timers and isinstance(raw, dict):
                interval = raw.get("interval_ms")
                if isinstance(interval, int) and interval > 0:
                    self.timers[name].interval_ms = interval

    def _schedule(self, entry: TimerEntry) -> None:
        entry.after_id = self.root.after(entry.interval_ms, lambda: self._run(entry.name))

    def _run(self, name: str) -> None:
        entry = self.timers.get(name)
        if entry is None:
            return

        if not self.is_paused:
            entry.callback()

        if entry.repeat and name in self.timers:
            self._schedule(entry)
        else:
            self.timers.pop(name, None)

    def _scaled_ms(self, interval_sec: float, *, use_debug_scale: bool = True) -> int:
        seconds = float(interval_sec)
        if use_debug_scale and config.DEBUG_MODE:
            seconds = max(0.01, seconds / self.debug_scale)
        return max(1, int(seconds * 1000))
