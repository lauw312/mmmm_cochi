"""Character rendering and sprite loading."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tkinter as tk
from PIL import Image, ImageDraw, ImageTk

from tamagotchi import config


BASE_STATES = ("default", "back", "rest")
PIXEL_BUTTON_OPTIONS = {
    "bg": "#FFD0E8",
    "activebackground": "#FFC0DC",
    "fg": "#2F2A28",
    "relief": tk.GROOVE,
    "bd": 3,
    "font": ("TkDefaultFont", 10, "bold"),
}


@dataclass(frozen=True)
class SpriteKey:
    pet_id: int
    state: str = "default"
    stage: str = "adult"


class AssetLoader:
    """Load sprite assets with generated fallbacks for missing PNG files."""

    def __init__(self, sprites_dir: Path = config.SPRITES_DIR) -> None:
        self.sprites_dir = sprites_dir
        self.idle_dir = sprites_dir / "idle"
        self._image_cache: dict[tuple[str, ...], Image.Image] = {}
        self._assets: dict[int, dict[str, Any]] | None = None

    def load_all(self) -> dict[int, dict[str, Any]]:
        """Preload all pet base, stage, and idle images."""
        if self._assets is not None:
            return self._copy_assets(self._assets)

        assets: dict[int, dict[str, Any]] = {}
        for pet in config.PET_TYPES:
            pet_id = int(pet["id"])
            base = {state: self.load_base(pet_id, state) for state in BASE_STATES}
            stage = {stage_name: self.load_sprite(pet_id, stage=stage_name) for stage_name in config.STAGES}
            idle = {
                action: self.load_idle_frames(pet_id, action)
                for action in config.IDLE_ACTIONS
            }
            assets[pet_id] = {"base": base, "stage": stage, "idle": idle}

        self._assets = assets
        return self._copy_assets(assets)

    def preload(self) -> None:
        self.load_all()

    def load_base(self, pet_id: int, state: str = "default") -> Image.Image:
        pet = self._pet_type(pet_id)
        path = self._find_base_path(pet, state)
        label = f"{pet['id']} {state}"
        return self._load_or_fallback(path, label=label)

    def load_sprite(self, pet_id: int, state: str = "default", stage: str = "adult") -> Image.Image:
        pet = self._pet_type(pet_id)
        normalized_state = "default" if state == "normal" else state
        stage_path = self._find_stage_path(pet, stage)

        if normalized_state == "default" and stage_path.exists():
            return self._load_or_fallback(stage_path, label=f"{pet['id']} {stage}")

        image = self.load_base(pet_id, normalized_state)
        return self._scale_for_stage(image, stage)

    def load_idle_frames(self, pet_id: int, action: str, stage: str = "adult") -> list[Image.Image]:
        pet = self._pet_type(pet_id)
        frames: list[Image.Image] = []

        for frame_no in range(1, config.IDLE_FRAME_COUNT + 1):
            path = self._find_idle_path(pet, action, frame_no)
            if path.exists():
                image = self._load_or_fallback(path, label=f"{action} {frame_no}")
                frames.append(self._scale_for_stage(image, stage))
            elif frames:
                frames.append(frames[-1].copy())

        if frames:
            return frames[: config.IDLE_FRAME_COUNT]

        return [
            self.load_sprite(pet_id, fallback_state, stage)
            for fallback_state in config.IDLE_FALLBACK_FRAMES
        ]

    def to_photo_image(self, image: Image.Image) -> ImageTk.PhotoImage:
        """Convert a PIL image to a Tk-compatible image."""
        return ImageTk.PhotoImage(image.convert("RGBA"))

    def _load_or_fallback(self, path: Path, *, label: str) -> Image.Image:
        cache_key = ("sprite", str(path), label)
        if cache_key not in self._image_cache:
            if path.exists():
                self._image_cache[cache_key] = Image.open(path).convert("RGBA")
            else:
                self._image_cache[cache_key] = self._fallback_image(label)
        return self._image_cache[cache_key].copy()

    def _scale_for_stage(self, image: Image.Image, stage: str) -> Image.Image:
        scale = config.STAGE_SCALE.get(stage, 1.0)
        if scale == 1.0:
            return image
        width = max(1, int(image.width * scale))
        height = max(1, int(image.height * scale))
        return image.resize((width, height), Image.Resampling.LANCZOS)

    def _base_path(self, pet: dict[str, int | str], state: str) -> Path:
        suffix = "" if state in {"default", "normal"} else f"_{state}"
        return self.sprites_dir / f"{pet['id']}{pet['name']}{suffix}.png"

    def _stage_path(self, pet: dict[str, int | str], stage: str) -> Path:
        return self.sprites_dir / f"{pet['id']}{pet['name']}_{stage}.png"

    def _find_base_path(self, pet: dict[str, int | str], state: str) -> Path:
        exact_path = self._base_path(pet, state)
        if exact_path.exists():
            return exact_path

        pet_id = pet["id"]
        if state in {"default", "normal"}:
            matches = [
                path
                for path in self.sprites_dir.glob(f"{pet_id}*.png")
                if "_" not in path.stem
            ]
        else:
            matches = list(self.sprites_dir.glob(f"{pet_id}*_{state}.png"))
        return sorted(matches)[0] if matches else exact_path

    def _find_stage_path(self, pet: dict[str, int | str], stage: str) -> Path:
        exact_path = self._stage_path(pet, stage)
        if exact_path.exists():
            return exact_path

        matches = list(self.sprites_dir.glob(f"{pet['id']}*_{stage}.png"))
        return sorted(matches)[0] if matches else exact_path

    def _find_idle_path(self, pet: dict[str, int | str], action: str, frame_no: int) -> Path:
        exact_path = self.idle_dir / f"{pet['id']}{pet['name']}_idle_{action}_{frame_no}.png"
        if exact_path.exists():
            return exact_path

        matches = list(self.idle_dir.glob(f"{pet['id']}*_idle_{action}_{frame_no}.png"))
        return sorted(matches)[0] if matches else exact_path

    def _pet_type(self, pet_id: int) -> dict[str, int | str]:
        for pet in config.PET_TYPES:
            if pet["id"] == pet_id:
                return pet
        raise ValueError(f"Unknown pet id: {pet_id}")

    def _fallback_image(self, label: str) -> Image.Image:
        image = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        outline = "#2F2A28"
        body = "#F7D36B"
        blush = "#FF9CB3"

        # Pixel-style temporary character. Replace by dropping PNGs into assets/sprites.
        draw.rectangle((28, 22, 68, 30), fill=outline)
        draw.rectangle((20, 30, 76, 70), fill=outline)
        draw.rectangle((28, 30, 68, 78), fill=outline)
        draw.rectangle((28, 30, 68, 70), fill=body)
        draw.rectangle((20, 38, 28, 58), fill=body)
        draw.rectangle((68, 38, 76, 58), fill=body)
        draw.rectangle((36, 44, 42, 50), fill=outline)
        draw.rectangle((54, 44, 60, 50), fill=outline)
        draw.rectangle((34, 56, 44, 60), fill=blush)
        draw.rectangle((52, 56, 62, 60), fill=blush)
        draw.rectangle((44, 62, 52, 66), fill=outline)
        draw.text((8, 82), label[:12], fill=outline)
        return image

    def _copy_assets(self, assets: dict[int, dict[str, Any]]) -> dict[int, dict[str, Any]]:
        copied: dict[int, dict[str, Any]] = {}
        for pet_id, pet_assets in assets.items():
            copied[pet_id] = {
                "base": {key: value.copy() for key, value in pet_assets["base"].items()},
                "stage": {key: value.copy() for key, value in pet_assets["stage"].items()},
                "idle": {
                    key: [frame.copy() for frame in frames]
                    for key, frames in pet_assets["idle"].items()
                },
            }
        return copied


def draw_dust(canvas: tk.Canvas, x: int, y: int, tag: str = "dust") -> tuple[int, ...]:
    """Draw a temporary clickable dust shape on a canvas."""
    size = config.DUST_SIZE
    half = size // 2
    points = [
        x,
        y - half,
        x + 4,
        y - 4,
        x + half,
        y,
        x + 4,
        y + 4,
        x,
        y + half,
        x - 4,
        y + 4,
        x - half,
        y,
        x - 4,
        y - 4,
    ]
    shadow = canvas.create_polygon(points, fill="#B58A00", outline="", tags=("dust", tag))
    star = canvas.create_polygon(
        [coord - 2 if index % 2 == 0 else coord - 2 for index, coord in enumerate(points)],
        fill=config.DUST_COLOR,
        outline="#2F2A28",
        width=1,
        tags=("dust", tag),
    )
    return shadow, star
