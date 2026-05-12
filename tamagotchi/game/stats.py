"""Stat calculation logic."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tamagotchi import config


DEFAULT_HUNGER = 8
DEFAULT_AFFECTION = 5
DEFAULT_STRESS = 0


@dataclass
class Stats:
    """Manage hunger, affection, stress, and mood transitions."""

    hunger: int = DEFAULT_HUNGER
    affection: int = DEFAULT_AFFECTION
    stress: int = DEFAULT_STRESS
    _change_callbacks: list[Callable[[str, int, int], None]] = field(default_factory=list, init=False)
    _runaway_callbacks: list[Callable[[], None]] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.hunger = _clamp(self.hunger)
        self.affection = _clamp(self.affection)
        self.stress = _clamp(self.stress)

    @property
    def mood(self) -> str:
        if self.stress <= config.MOOD_HAPPY_MAX:
            return "happy"
        if self.stress <= config.MOOD_NORMAL_MAX:
            return "normal"
        if self.stress <= config.MOOD_SAD_MAX:
            return "sad"
        if self.stress == config.MOOD_SICK:
            return "sick"
        return "bad"

    def on_change(self, callback: Callable[[str, int, int], None]) -> None:
        self._change_callbacks.append(callback)

    def on_runaway(self, callback: Callable[[], None]) -> None:
        self._runaway_callbacks.append(callback)

    def change_hunger(self, amount: int) -> None:
        self._set_stat("hunger", self.hunger + int(amount))

    def change_affection(self, amount: int) -> None:
        self._set_stat("affection", self.affection + int(amount))

    def change_stress(self, amount: int) -> None:
        self._set_stat("stress", self.stress + int(amount))

    def feed(self, food_type: str) -> None:
        if food_type == "meat":
            self.change_hunger(config.HUNGER_MEAT)
            return
        if food_type == "cookie":
            self.change_hunger(config.HUNGER_COOKIE)
            self.change_affection(1)
            return
        raise ValueError(f"Unknown food type: {food_type}")

    def do_affection_action(self, action: str) -> bool:
        if self.mood in {"sick", "bad"} and action in {"hug", "play"}:
            return False

        affection_amount = {
            "pet": config.AFFECTION_PET,
            "hug": config.AFFECTION_HUG,
            "play": config.AFFECTION_PLAY,
            "clean": config.AFFECTION_CLEAN,
        }.get(action)
        if affection_amount is None:
            raise ValueError(f"Unknown affection action: {action}")

        self.change_affection(affection_amount)
        self.change_stress(-config.STRESS_REDUCE)
        return True

    def tick_hunger(self) -> None:
        self.change_hunger(-config.HUNGER_DECREASE)

    def tick_starving(self) -> None:
        if self.hunger > config.STAT_MIN:
            return
        self.change_affection(-config.STARVING_AFFECTION_DECREASE)
        self.change_stress(config.STARVING_STRESS_INCREASE)

    def tick_stress(self, dust_count: int) -> None:
        if dust_count >= config.DUST_STRESS_THR2:
            self.change_stress(config.STRESS_DUST_5)
        elif dust_count >= config.DUST_STRESS_THR1:
            self.change_stress(config.STRESS_DUST_3)

    def to_dict(self) -> dict[str, int]:
        return {
            "hunger": self.hunger,
            "affection": self.affection,
            "stress": self.stress,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Stats":
        return cls(
            hunger=_safe_int(data.get("hunger"), DEFAULT_HUNGER),
            affection=_safe_int(data.get("affection"), DEFAULT_AFFECTION),
            stress=_safe_int(data.get("stress"), DEFAULT_STRESS),
        )

    def _set_stat(self, name: str, value: int) -> None:
        old_value = int(getattr(self, name))
        new_value = _clamp(value)
        if old_value == new_value:
            return

        setattr(self, name, new_value)
        for callback in self._change_callbacks:
            callback(name, old_value, new_value)

        if name == "stress" and new_value > old_value:
            for stress_level in range(old_value + 1, new_value + 1):
                if stress_level % 2 == 0:
                    self.change_affection(-1)

        if name == "stress" and old_value < config.MOOD_BAD <= new_value:
            for callback in self._runaway_callbacks:
                callback()


def _clamp(value: int) -> int:
    return max(config.STAT_MIN, min(config.STAT_MAX, int(value)))


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
