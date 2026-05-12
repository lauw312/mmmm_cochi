"""JSON save/load helpers."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any

from tamagotchi import config
from tamagotchi.game.dust import DustManager
from tamagotchi.game.pet import Pet
from tamagotchi.game.stats import Stats


SAVE_VERSION = "1.0"


class SaveManager:
    """Persist game state to save/save.json."""

    def __init__(self, path: Path = config.SAVE_FILE) -> None:
        self.path = path

    def save(
        self,
        *,
        pet: Pet | None,
        stats: Stats | None,
        dust_manager: DustManager | None,
        timers: dict[str, Any] | None = None,
    ) -> None:
        if pet is None or stats is None:
            return

        config.ensure_runtime_dirs()
        data = {
            "version": SAVE_VERSION,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "pet": pet.to_dict(),
            "stats": stats.to_dict(),
            "dust": dust_manager.to_dict() if dust_manager is not None else DustManager().to_dict(),
            "timers": timers or {},
        }
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def delete(self) -> None:
        try:
            self.path.unlink()
        except (FileNotFoundError, PermissionError):
            pass
