"""PNG image log helpers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from tamagotchi import config
from tamagotchi.ui.character import AssetLoader


class LogManager:
    """Create simple PNG snapshots for important events."""

    def __init__(self, logs_dir: Path = config.LOGS_DIR, asset_loader: AssetLoader | None = None) -> None:
        self.logs_dir = logs_dir
        self.asset_loader = asset_loader or AssetLoader()

    def save_snapshot(self, event: str, pet: Any, stats: Any) -> Path:
        config.ensure_runtime_dirs()
        timestamp = datetime.now().strftime(config.LOG_DATE_FORMAT)
        path = self.logs_dir / f"{timestamp}_{event}.png"

        image = Image.new("RGBA", (400, 300), config.BG_COLOR)
        draw = ImageDraw.Draw(image)

        draw.text((16, 14), f"Pixel Tamagotchi - {event}", fill="#2F2A28")
        draw.text((16, 34), datetime.now().strftime("%Y-%m-%d %H:%M"), fill="#6D625D")

        sprite = self.asset_loader.load_sprite(pet.type_id, stage=pet.stage).convert("RGBA")
        sprite.thumbnail((110, 110), Image.Resampling.NEAREST)
        image.alpha_composite(sprite, ((400 - sprite.width) // 2, 66))

        draw.text((24, 190), f"Pet: {pet.name}", fill="#2F2A28")
        draw.text((24, 210), f"Stage: {pet.stage}", fill="#2F2A28")
        draw.text((24, 230), f"Hunger: {stats.hunger}/10", fill="#2F2A28")
        draw.text((150, 230), f"Love: {stats.affection}/10", fill="#2F2A28")
        draw.text((270, 230), f"Stress: {stats.stress}/10", fill="#2F2A28")
        draw.text((24, 252), f"Mood: {stats.mood}", fill="#2F2A28")

        image.save(path)
        self.cleanup_old_logs()
        return path

    def get_recent_logs(self, count: int = 10) -> list[Path]:
        if not self.logs_dir.exists():
            return []
        return sorted(self.logs_dir.glob("*.png"), reverse=True)[:count]

    def cleanup_old_logs(self, keep: int = 30) -> None:
        logs = self.get_recent_logs(keep + 100)
        for path in logs[keep:]:
            try:
                path.unlink()
            except OSError:
                pass
