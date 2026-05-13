"""Manual smoke checks for balancing and regression testing.

Run:
    python -m tamagotchi.game.smoke_tests
"""

from __future__ import annotations

import tkinter as tk

from tamagotchi import config
from tamagotchi.game.dust import DustManager
from tamagotchi.game.idle import get_weights
from tamagotchi.game.pet import Pet
from tamagotchi.game.save_manager import SaveManager
from tamagotchi.game.stats import Stats
from tamagotchi.game.timer import TimerManager


def run() -> None:
    stats = Stats()
    stats.feed("meat")
    assert stats.hunger == 10
    stats.tick_hunger()
    assert stats.hunger == 8
    stats.do_affection_action("pet")
    assert stats.affection == 7

    starving = Stats(hunger=0, affection=5, stress=0)
    starving.tick_starving()
    assert starving.affection == 4
    assert starving.stress == 1

    stats.stress = 8
    assert stats.mood == "sad"
    stats.change_stress(1)
    assert stats.mood == "sick"
    assert not stats.do_affection_action("play")

    pet = Pet(1, stats=Stats())
    assert pet.stage == "egg"
    pet.tick_growth(30)
    assert pet.stage == "kid"
    assert pet.can_do("feed")
    assert pet.can_do("play")

    dust = DustManager()
    first = dust.spawn(120, 90)
    assert dust.count == 1
    assert dust.remove_at(first.x, first.y) is not None
    assert dust.count == 0

    weights = get_weights(Stats(hunger=2, affection=8, stress=2))
    assert weights["sleep"] > weights["normal"]
    assert weights["cute"] > weights["normal"]

    root = tk.Tk()
    root.withdraw()
    timers = TimerManager(root)
    timers.register("test", 1, lambda: None)
    assert "test" in timers.to_dict()
    timers.cancel_all()
    root.destroy()

    save = SaveManager(config.SAVE_DIR / "smoke_test_save.json")
    save.save(pet=pet, stats=stats, dust_manager=dust, timers={})
    loaded = save.load()
    assert loaded is not None
    assert loaded["pet"]["stage"] == "kid"
    save.delete()

    print("smoke checks ok")


if __name__ == "__main__":
    run()
