"""Dust spawning and removal logic."""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Any

from tamagotchi import config


@dataclass
class Dust:
    id: int
    x: int
    y: int
    item_ids: tuple[int, ...] = ()


@dataclass
class DustManager:
    """Track dust positions, spawn timing, and click removal."""

    max_count: int = config.DUST_MAX
    dust_list: list[Dust] = field(default_factory=list)
    spawn_timer: int = field(default_factory=lambda: random.randint(config.DUST_SPAWN_MIN, config.DUST_SPAWN_MAX))
    _next_id: int = 1

    @property
    def count(self) -> int:
        return len(self.dust_list)

    def tick_spawn(self, width: int, height: int, elapsed_seconds: int = 1) -> Dust | None:
        """Advance the spawn timer and return a new dust item when spawned."""
        self.spawn_timer -= max(0, int(elapsed_seconds))
        if self.spawn_timer > 0:
            return None

        self._reset_spawn_timer()
        if self.count >= self.max_count:
            return None
        return self.spawn(width, height)

    def spawn(self, width: int, height: int) -> Dust:
        """Create one dust position within the playable canvas."""
        margin = max(config.DUST_SIZE, 18)
        max_x = max(margin, width - margin)
        max_y = max(margin, height - margin)
        min_y = min(max_y, margin + 18)
        dust = Dust(
            id=self._next_id,
            x=random.randint(margin, max_x),
            y=random.randint(min_y, max_y),
        )
        self._next_id += 1
        self.dust_list.append(dust)
        return dust

    def attach_items(self, dust_id: int, item_ids: tuple[int, ...]) -> None:
        for index, dust in enumerate(self.dust_list):
            if dust.id == dust_id:
                self.dust_list[index] = Dust(dust.id, dust.x, dust.y, item_ids)
                return

    def remove_at(self, x: int, y: int, radius: int = 20) -> Dust | None:
        """Remove and return dust close to a click position."""
        radius_sq = radius * radius
        for index, dust in enumerate(self.dust_list):
            dx = dust.x - x
            dy = dust.y - y
            if dx * dx + dy * dy <= radius_sq:
                return self.dust_list.pop(index)
        return None

    def remove_all(self) -> list[Dust]:
        removed = list(self.dust_list)
        self.dust_list.clear()
        return removed

    def to_dict(self) -> dict[str, Any]:
        return {
            "spawn_timer": self.spawn_timer,
            "dust": [{"id": dust.id, "x": dust.x, "y": dust.y} for dust in self.dust_list],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DustManager":
        manager = cls()
        manager.spawn_timer = _safe_int(data.get("spawn_timer"), manager.spawn_timer)
        manager.dust_list = []

        for raw in data.get("dust", []):
            if not isinstance(raw, dict):
                continue
            dust = Dust(
                id=_safe_int(raw.get("id"), manager._next_id),
                x=_safe_int(raw.get("x"), 0),
                y=_safe_int(raw.get("y"), 0),
            )
            manager.dust_list.append(dust)
            manager._next_id = max(manager._next_id, dust.id + 1)

        return manager

    def _reset_spawn_timer(self) -> None:
        self.spawn_timer = random.randint(config.DUST_SPAWN_MIN, config.DUST_SPAWN_MAX)


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
