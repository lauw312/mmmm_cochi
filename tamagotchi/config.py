"""Shared configuration for Pixel Tamagotchi."""

from __future__ import annotations

from pathlib import Path


APP_NAME = "Pixel Tamagotchi"
WINDOW_TITLE = "Pixel Tamagotchi"
WINDOW_WIDTH = 520
WINDOW_HEIGHT = 620
FPS = 10
FRAME_INTERVAL_MS = int(1000 / FPS)
BG_COLOR = "#FFF8F0"

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
BUTTONS_DIR = ASSETS_DIR / "buttons"
IDLE_SPRITES_DIR = SPRITES_DIR / "idle"
SOUNDS_DIR = ASSETS_DIR / "sounds"
LOG_DIR = "logs"
SAVE_DIR_NAME = "save"
LOGS_DIR = BASE_DIR / "logs"
SAVE_DIR = BASE_DIR / "save"
SAVE_FILE = SAVE_DIR / "save.json"
LOG_DATE_FORMAT = "%Y%m%d_%H%M%S"

HUNGER_DECREASE_INTERVAL = 600
DUST_SPAWN_MIN = 600
DUST_SPAWN_MAX = 1200
STRESS_TICK_INTERVAL = 600
GROWTH_INTERVAL = 3600
EGG_HATCH_TIME = 30
IDLE_SWITCH_MIN = 30
IDLE_SWITCH_MAX = 60

DEBUG_MODE = True
DEBUG_TIME_SCALE = 6

STAT_MAX = 10
STAT_MIN = 0

HUNGER_MEAT = 4
HUNGER_COOKIE = 2
HUNGER_DECREASE = 2
STARVING_TICK_INTERVAL = 60
STARVING_AFFECTION_DECREASE = 1
STARVING_STRESS_INCREASE = 1

AFFECTION_PET = 2
AFFECTION_HUG = 3
AFFECTION_PLAY = 5
AFFECTION_CLEAN = 2
STRESS_REDUCE = 2

STRESS_DUST_3 = 1
STRESS_DUST_5 = 2

MOOD_HAPPY_MAX = 3
MOOD_NORMAL_MAX = 6
MOOD_SAD_MAX = 8
MOOD_SICK = 9
MOOD_BAD = 10

GROWTH_MIN_MEAL = 5
GROWTH_MIN_AFFECTION = 1
GROWTH_MIN_CARE = 1

PET_TYPES = [
    {"id": 1, "name": "Memu"},
    {"id": 2, "name": "Toto"},
    {"id": 3, "name": "Mimi"},
    {"id": 4, "name": "Mimo"},
    {"id": 5, "name": "Maro"},
]

STAGES = ["egg", "kid", "teen", "adult"]

STAGE_SCALE = {
    "egg": 0.5,
    "kid": 0.7,
    "teen": 0.85,
    "adult": 1.0,
}

IDLE_ACTIONS = ["normal", "sleep", "walk", "cute"]
IDLE_FRAME_COUNT = 3
IDLE_FALLBACK_FRAMES = ["normal", "rest"]
IDLE_WEIGHT = {
    "normal": {"default": 40},
    "sleep": {"hunger_lte": 3, "weight": 40},
    "walk": {"stress_lte": 4, "weight": 30},
    "cute": {"affection_gte": 7, "weight": 50},
}

DUST_MAX = 10
DUST_STRESS_THR1 = 3
DUST_STRESS_THR2 = 5
DUST_COLOR = "#FFD700"
DUST_SIZE = 20

MINIGAME_ROUNDS = 3
MINIGAME_MAX_ATTEMPTS = 3
MINIGAME_BAR_SPEED = 4
MINIGAME_SUCCESS_ZONE = 0.25


def scaled_seconds(seconds: int | float) -> int:
    """Return timer seconds adjusted by debug time scale."""
    if not DEBUG_MODE:
        return int(seconds)
    return max(1, int(seconds / DEBUG_TIME_SCALE))


def ensure_runtime_dirs() -> None:
    """Create directories used at runtime for generated files."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    BUTTONS_DIR.mkdir(parents=True, exist_ok=True)
