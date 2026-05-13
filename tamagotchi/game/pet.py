"""Pet state and growth logic."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tamagotchi import config


STAGE_ACTIONS: dict[str, tuple[str, ...]] = {
    "egg": (),
    "kid": ("feed", "pet", "hug", "play", "clean"),
    "teen": ("feed", "pet", "hug", "play", "clean"),
    "adult": ("feed", "pet", "hug", "play", "clean", "restart"),
}

NEXT_STAGE: dict[str, str] = {
    "egg": "kid",
    "kid": "teen",
    "teen": "adult",
}


@dataclass
class Pet:
    """Track pet identity, growth stage, and growth-related counters."""

    type_id: int
    stats: Any | None = None
    stage: str = "egg"
    meal_count: int = 0
    affection_count: int = 0
    care_count: int = 0
    stage_elapsed: int = 0
    _evolve_callbacks: list[Callable[["Pet", str, str], None]] = field(default_factory=list, init=False)
    _restart_callbacks: list[Callable[["Pet"], None]] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.type_id = int(self.type_id)
        self._pet_type()
        if self.stage not in config.STAGES:
            raise ValueError(f"Unknown growth stage: {self.stage}")
        self.meal_count = max(0, int(self.meal_count))
        self.affection_count = max(0, int(self.affection_count))
        self.care_count = max(0, int(self.care_count))
        self.stage_elapsed = max(0, int(self.stage_elapsed))

    @property
    def name(self) -> str:
        """Return the configured name for this pet type."""
        return str(self._pet_type()["name"])

    @property
    def available_actions(self) -> tuple[str, ...]:
        """Return actions available in the current growth stage."""
        return STAGE_ACTIONS[self.stage]

    @property
    def is_final_stage(self) -> bool:
        return self.stage == "adult"

    def on_evolve(self, callback: Callable[["Pet", str, str], None]) -> None:
        """Register a callback called as callback(pet, old_stage, new_stage)."""
        self._evolve_callbacks.append(callback)

    def on_restart(self, callback: Callable[["Pet"], None]) -> None:
        """Register a callback called when the pet is restarted."""
        self._restart_callbacks.append(callback)

    def can_do(self, action: str) -> bool:
        """Return whether an action is allowed for this pet right now."""
        if action not in self.available_actions:
            return False
        if action in {"hug", "play"} and self._is_sick_or_bad():
            return False
        return True

    def record_meal(self) -> None:
        self.meal_count += 1

    def record_affection(self) -> None:
        self.affection_count += 1

    def record_care(self) -> None:
        self.care_count += 1

    def tick_growth(self, seconds: int = 1) -> bool:
        """Advance stage time and evolve if all requirements are satisfied."""
        self.stage_elapsed += max(0, int(seconds))
        if self.can_evolve():
            self.evolve()
            return True
        return False

    def can_evolve(self) -> bool:
        """Return whether the pet currently satisfies evolution requirements."""
        if self.stage == "egg":
            return self.stage_elapsed >= config.scaled_seconds(config.EGG_HATCH_TIME)
        if self.stage in {"kid", "teen"}:
            return (
                self.stage_elapsed >= config.scaled_seconds(config.GROWTH_INTERVAL)
                and self.meal_count >= config.GROWTH_MIN_MEAL
                and self.affection_count >= config.GROWTH_MIN_AFFECTION
                and self.care_count >= config.GROWTH_MIN_CARE
            )
        return False

    def evolve(self) -> bool:
        """Move to the next growth stage if possible."""
        if not self.can_evolve():
            return False

        old_stage = self.stage
        self.stage = NEXT_STAGE[old_stage]
        self._reset_growth_counters()

        for callback in self._evolve_callbacks:
            callback(self, old_stage, self.stage)
        return True

    def restart(self, type_id: int | None = None, stats: Any | None = None) -> None:
        """Reset the pet back to a new egg."""
        if type_id is not None:
            self.type_id = int(type_id)
            self._pet_type()
        if stats is not None:
            self.stats = stats

        self.stage = "egg"
        self._reset_growth_counters()

        for callback in self._restart_callbacks:
            callback(self)

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-serializable pet state."""
        data: dict[str, Any] = {
            "type_id": self.type_id,
            "stage": self.stage,
            "meal_count": self.meal_count,
            "affection_count": self.affection_count,
            "care_count": self.care_count,
            "stage_elapsed": self.stage_elapsed,
        }
        if self.stats is not None and hasattr(self.stats, "to_dict"):
            data["stats"] = self.stats.to_dict()
        return data

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        stats: Any | None = None,
        stats_factory: Callable[[dict[str, Any]], Any] | None = None,
    ) -> "Pet":
        """Create a pet from saved state.

        stats_factory can be supplied by TASK 03 once Stats.from_dict exists.
        """
        stats_data = data.get("stats")
        if stats is None and stats_factory is not None and isinstance(stats_data, dict):
            stats = stats_factory(stats_data)

        return cls(
            type_id=_safe_int(data.get("type_id"), default=1),
            stats=stats,
            stage=_safe_stage(data.get("stage")),
            meal_count=_safe_int(data.get("meal_count"), default=0),
            affection_count=_safe_int(data.get("affection_count"), default=0),
            care_count=_safe_int(data.get("care_count"), default=0),
            stage_elapsed=_safe_int(data.get("stage_elapsed"), default=0),
        )

    def _reset_growth_counters(self) -> None:
        self.meal_count = 0
        self.affection_count = 0
        self.care_count = 0
        self.stage_elapsed = 0

    def _is_sick_or_bad(self) -> bool:
        mood = getattr(self.stats, "mood", None)
        return mood in {"sick", "bad"}

    def _pet_type(self) -> dict[str, int | str]:
        for pet in config.PET_TYPES:
            if pet["id"] == self.type_id:
                return pet
        raise ValueError(f"Unknown pet type id: {self.type_id}")


def _safe_int(value: Any, *, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_stage(value: Any) -> str:
    return str(value) if value in config.STAGES else "egg"
