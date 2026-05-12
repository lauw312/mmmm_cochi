"""Idle animation selection logic."""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Any

from PIL import Image, ImageEnhance

from tamagotchi import config


BASE_WEIGHTS = {
    "normal": 40,
    "sleep": 10,
    "walk": 10,
    "cute": 10,
}

FRAME_INTERVAL_MS = 650
INTERACTION_PAUSE_SECONDS = 3


def get_weights(stats: Any) -> dict[str, int]:
    """Return weighted idle action probabilities for the current stats."""
    weights = dict(BASE_WEIGHTS)

    if getattr(stats, "hunger", config.STAT_MAX) <= 3:
        weights["sleep"] += 40
    if getattr(stats, "stress", config.STAT_MAX) <= 4:
        weights["walk"] += 30
    if getattr(stats, "affection", config.STAT_MIN) >= 7:
        weights["cute"] += 50

    if getattr(stats, "mood", "normal") in {"sick", "bad"}:
        weights["walk"] = 0
        weights["cute"] = 0

    return weights


@dataclass
class IdleController:
    """Choose idle actions and expose current animation frame information."""

    frames: dict[str, list[Image.Image]]
    current_action: str = "normal"
    current_frame: int = 0
    frame_timer_ms: int = 0
    switch_timer_seconds: int = 0
    is_interrupted: bool = False
    _interrupt_remaining_seconds: int = 0
    _switch_after_seconds: int = field(default_factory=lambda: random.randint(config.IDLE_SWITCH_MIN, config.IDLE_SWITCH_MAX))

    def tick_frame(self, elapsed_ms: int = FRAME_INTERVAL_MS) -> None:
        """Advance the current animation frame."""
        if self.is_interrupted:
            return

        self.frame_timer_ms += max(0, int(elapsed_ms))
        if self.frame_timer_ms < FRAME_INTERVAL_MS:
            return

        self.frame_timer_ms = 0
        frames = self._current_frames()
        if frames:
            self.current_frame = (self.current_frame + 1) % len(frames)

    def tick_switch(self, stats: Any, elapsed_seconds: int = 1) -> None:
        """Switch idle actions after the configured randomized interval."""
        if self.is_interrupted:
            self._interrupt_remaining_seconds -= max(0, int(elapsed_seconds))
            if self._interrupt_remaining_seconds <= 0:
                self.is_interrupted = False
                self.switch_timer_seconds = 0
            return

        self.switch_timer_seconds += max(0, int(elapsed_seconds))
        if self.switch_timer_seconds < self._switch_after_seconds:
            return

        self.choose_next_action(stats)

    def choose_next_action(self, stats: Any) -> str:
        """Pick a new idle action from stat-based weights."""
        weights = get_weights(stats)
        actions = list(weights)
        selected = random.choices(actions, weights=[weights[action] for action in actions], k=1)[0]
        self.current_action = selected
        self.current_frame = 0
        self.frame_timer_ms = 0
        self.switch_timer_seconds = 0
        self._switch_after_seconds = random.randint(config.IDLE_SWITCH_MIN, config.IDLE_SWITCH_MAX)
        return selected

    def interrupt(self, seconds: int = INTERACTION_PAUSE_SECONDS) -> None:
        """Pause idle animation temporarily after user interaction."""
        self.is_interrupted = True
        self._interrupt_remaining_seconds = max(1, int(seconds))
        self.current_action = "normal"
        self.current_frame = 0
        self.frame_timer_ms = 0

    def get_current_image(self) -> Image.Image:
        """Return the current PIL image frame."""
        frames = self._current_frames()
        if not frames:
            raise ValueError("IdleController has no frames to display")

        frame = frames[min(self.current_frame, len(frames) - 1)].copy()
        if self.current_action == "sleep":
            return ImageEnhance.Brightness(frame).enhance(0.7)
        return frame

    def get_offset(self) -> tuple[int, int]:
        """Return a canvas offset for the current idle action."""
        if self.is_interrupted:
            return (0, 0)
        if self.current_action == "walk":
            return ((-3, 0, 3, 0)[self.current_frame % 4], 0)
        if self.current_action == "cute":
            return (0, (0, -3, 0, 3)[self.current_frame % 4])
        return (0, 0)

    def get_overlay_text(self) -> str | None:
        """Return optional text drawn near the pet."""
        if not self.is_interrupted and self.current_action == "sleep":
            return "Zzz"
        return None

    def _current_frames(self) -> list[Image.Image]:
        frames = self.frames.get(self.current_action)
        if frames:
            return frames
        return self.frames.get("normal", [])
