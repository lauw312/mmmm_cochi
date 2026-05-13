"""Main application window."""

from __future__ import annotations

from collections.abc import Callable
import random
import tkinter as tk
from tkinter import messagebox

from PIL import Image

from tamagotchi import config
from tamagotchi.game.dust import Dust, DustManager
from tamagotchi.game.idle import FRAME_INTERVAL_MS, IdleController
from tamagotchi.game.log_manager import LogManager
from tamagotchi.game.pet import Pet
from tamagotchi.game.save_manager import SaveManager
from tamagotchi.game.stats import Stats
from tamagotchi.game.timer import TimerManager
from tamagotchi.ui.character import AssetLoader, PIXEL_BUTTON_OPTIONS, draw_dust


DEVICE_PINK = "#FF4FA0"
DEVICE_LIGHT_PINK = "#FF9AC7"
DEVICE_DARK_PINK = "#E93486"
SCREEN_BG = "#FFFFFF"
SCREEN_SHADOW = "#A9C6BA"
INK = "#2F2A28"
DEVICE_W = 520
DEVICE_H = 600
DEVICE_IMAGE_HEIGHT = 520
SCREEN_CENTER_X = 260
SCREEN_CENTER_Y = 276
SCREEN_SIZE = 300
SIDE_PANEL_WIDTH = 46
ACTION_BUTTON_WIDTH = 36
ACTION_BUTTON_HEIGHT = 34
PET_VISUAL_Y_OFFSET = 24


class StatMeter(tk.Canvas):
    """Compact pixel-style icon and 10-cell meter for one stat."""

    def __init__(self, master: tk.Misc, *, icon: str, fill: str) -> None:
        super().__init__(master, width=72, height=28, bg=SCREEN_BG, highlightthickness=0)
        self.icon = icon
        self.fill = fill
        self.draw(0)

    def draw(self, value: int) -> None:
        value = max(config.STAT_MIN, min(config.STAT_MAX, int(value)))
        self.delete("all")
        self._draw_icon()
        self.create_rectangle(24, 9, 70, 20, fill="#E6D8CC", outline="")
        for index in range(config.STAT_MAX):
            x1 = 27 + index * 4
            color = self.fill if index < value else "#F8EEE5"
            self.create_rectangle(x1, 12, x1 + 2, 17, fill=color, outline="")

    def _draw_icon(self) -> None:
        if self.icon == "hunger":
            self.create_rectangle(3, 14, 14, 21, fill="#D86B2A", outline=INK, width=1)
            self.create_rectangle(11, 9, 21, 15, fill="#F5B45C", outline=INK, width=1)
            return
        if self.icon == "affection":
            points = (13, 24, 4, 15, 4, 9, 10, 7, 13, 10, 17, 7, 22, 9, 22, 15)
            self.create_polygon(points, fill="#F25F8C", outline=INK, width=1)
            return
        self.create_oval(4, 5, 22, 23, fill="#FF6B6B", outline=INK, width=1)
        self.create_rectangle(9, 11, 11, 14, fill=INK, outline="")
        self.create_rectangle(16, 11, 18, 14, fill=INK, outline="")
        self.create_line(9, 20, 13, 17, 18, 20, fill=INK, width=1)
        self.create_text(23, 7, text="!", fill="#C92A2A", font=("TkDefaultFont", 9, "bold"))


class MoodIcon(tk.Canvas):
    """Small mood face icon."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, width=28, height=24, bg=SCREEN_BG, highlightthickness=0)
        self.draw("normal")

    def draw(self, mood: str) -> None:
        self.delete("all")
        colors = {
            "happy": "#FFD86B",
            "normal": "#DDE5F0",
            "sad": "#8DC7FF",
            "sick": "#9BE38F",
            "bad": "#FF7A7A",
        }
        fill = colors.get(mood, colors["normal"])
        self.create_oval(5, 3, 23, 21, fill=fill, outline=INK, width=1)

        if mood == "bad":
            self.create_line(9, 8, 12, 10, fill=INK, width=1)
            self.create_line(19, 8, 16, 10, fill=INK, width=1)
            self.create_line(10, 17, 18, 15, fill=INK, width=1)
            return

        if mood == "sick":
            self.create_line(9, 8, 12, 11, fill=INK, width=1)
            self.create_line(12, 8, 9, 11, fill=INK, width=1)
            self.create_line(16, 8, 19, 11, fill=INK, width=1)
            self.create_line(19, 8, 16, 11, fill=INK, width=1)
            self.create_line(10, 16, 18, 16, fill=INK, width=1)
            return

        self.create_rectangle(9, 9, 11, 11, fill=INK, outline="")
        self.create_rectangle(17, 9, 19, 11, fill=INK, outline="")
        if mood == "happy":
            self.create_arc(9, 10, 19, 19, start=200, extent=140, style=tk.ARC, outline=INK, width=1)
        elif mood == "sad":
            self.create_arc(9, 15, 19, 23, start=20, extent=140, style=tk.ARC, outline=INK, width=1)
        else:
            self.create_line(10, 16, 18, 16, fill=INK, width=1)


class MainWindow(tk.Frame):
    """Interactive main window drawn inside a small toy-device shell."""

    def __init__(self, master: tk.Misc, *, has_save: bool = False) -> None:
        super().__init__(master, bg=config.BG_COLOR, width=config.WINDOW_WIDTH, height=config.WINDOW_HEIGHT)
        self.has_save = has_save
        self.asset_loader = AssetLoader()
        self.save_manager = SaveManager()
        self.log_manager = LogManager(asset_loader=self.asset_loader)
        self.timer_manager = TimerManager(self)
        self.stats: Stats | None = None
        self.pet: Pet | None = None
        self.idle_controller: IdleController | None = None
        self.dust_manager: DustManager | None = None
        self.device_canvas: tk.Canvas | None = None
        self.screen_frame: tk.Frame | None = None
        self.canvas: tk.Canvas | None = None
        self._game_body_frame: tk.Frame | None = None
        self._device_image: tk.PhotoImage | None = None
        self._sprite_image: tk.PhotoImage | None = None
        self._select_images: list[tk.PhotoImage] = []
        self._button_images: dict[str, tk.PhotoImage] = {}
        self._bob_index = 0
        self._effect_locked = False
        self._evolve_scale = 1.0
        self._full_indicator_until = 0
        self._drag_start: tuple[int, int] | None = None
        self._status_var = tk.StringVar(value="")
        self._stage_var = tk.StringVar(value="")
        self._mood_var = tk.StringVar(value="")
        self._floating_message = ""
        self._floating_message_until = 0
        self._floating_heart = False
        self._jump_frames: list[int] = []
        self._action_buttons: dict[str, tk.Button] = {}
        self._button_panel: tk.Frame | None = None
        self._side_panel: tk.Frame | None = None
        self._button_action_locked = False
        self._stat_meters: dict[str, StatMeter] = {}
        self._hud_frame: tk.Frame | None = None
        self._mood_icon: MoodIcon | None = None
        self._overlay_frame: tk.Frame | None = None
        self._minigame_canvas: tk.Canvas | None = None
        self._food_choices_visible = False
        self._food_choice_boxes: dict[str, tuple[int, int, int, int]] = {}
        self._affection_choices_visible = False
        self._affection_choice_boxes: dict[str, tuple[int, int, int, int]] = {}
        self._play_choices_visible = False
        self._play_choice_boxes: dict[str, tuple[int, int, int, int]] = {}
        self._choice_after_id: str | None = None
        self._minigame_status = tk.StringVar(value="")
        self._minigame_after_id: str | None = None
        self._minigame_type = "timing"
        self._minigame_bar_pos = 0.0
        self._minigame_bar_direction = 1
        self._minigame_success = 0
        self._minigame_attempts = 0
        self._minigame_target: tuple[int, int] = (0, 0)
        self._minigame_pick_answer = 0
        self._minigame_pick_boxes: dict[int, tuple[int, int, int, int]] = {}
        self._roulette_canvas: tk.Canvas | None = None
        self._roulette_button: tk.Button | None = None
        self._roulette_after_id: str | None = None
        self._roulette_index = 0
        self._roulette_pet_id = 1
        self._roulette_final_pet_id = 1
        self._roulette_total_ticks = 24
        self._drag_offset = (0, 0)
        self._screen_center_x = SCREEN_CENTER_X
        self._screen_center_y = SCREEN_CENTER_Y
        self._screen_width = SCREEN_SIZE
        self._screen_height = SCREEN_SIZE
        self.pack_propagate(False)
        if not self._try_load_saved_game():
            self._show_pet_select()

    def _clear(self) -> None:
        self._clear_canvas_choices()
        for child in self.winfo_children():
            child.destroy()
        self._action_buttons.clear()
        self._button_panel = None
        self._side_panel = None
        self._stat_meters.clear()
        self._hud_frame = None
        self._mood_icon = None
        self._select_images.clear()
        self._button_images.clear()
        self.canvas = None
        self.device_canvas = None
        self.screen_frame = None
        self._game_body_frame = None
        self._overlay_frame = None
        self._minigame_canvas = None
        if self._roulette_after_id is not None:
            try:
                self.after_cancel(self._roulette_after_id)
            except tk.TclError:
                pass
        self._roulette_canvas = None
        self._roulette_button = None
        self._roulette_after_id = None
        self._food_choices_visible = False
        self._food_choice_boxes.clear()
        self._affection_choices_visible = False
        self._affection_choice_boxes.clear()
        self._play_choices_visible = False
        self._play_choice_boxes.clear()

    def _new_device(self) -> tk.Canvas:
        device = tk.Canvas(self, width=DEVICE_W, height=DEVICE_H, bg=config.BG_COLOR, highlightthickness=0)
        device.pack(pady=8)

        image = Image.open(config.ASSETS_DIR / "main.jpg").convert("RGBA")
        scale = DEVICE_IMAGE_HEIGHT / image.height
        image = image.resize((int(image.width * scale), DEVICE_IMAGE_HEIGHT), Image.Resampling.NEAREST)
        self._device_image = self.asset_loader.to_photo_image(image)
        image_left = (DEVICE_W - image.width) // 2
        image_top = 8
        device.create_image(DEVICE_W // 2, image_top, image=self._device_image, anchor="n")

        lcd_left, lcd_top, lcd_right, lcd_bottom = _find_mint_screen_bounds(image)
        screen_left = image_left + lcd_left
        screen_top = image_top + lcd_top
        screen_right = image_left + lcd_right
        screen_bottom = image_top + lcd_bottom

        self._screen_width = screen_right - screen_left + 1
        self._screen_height = screen_bottom - screen_top + 1
        self._screen_center_x = screen_left + self._screen_width // 2
        self._screen_center_y = screen_top + self._screen_height // 2
        device.create_rectangle(screen_left, screen_top, screen_right, screen_bottom, fill=SCREEN_BG, outline="")
        self.device_canvas = device
        return device

    def _show_pet_select(self) -> None:
        self.pet = None
        self.stats = None
        self.idle_controller = None
        self.dust_manager = None
        self._effect_locked = False
        self._evolve_scale = 1.0
        self.timer_manager.cancel_all()
        self._clear()
        device = self._new_device()

        screen = tk.Frame(device, bg=SCREEN_BG, width=self._screen_width, height=self._screen_height)
        self.screen_frame = screen
        screen.pack_propagate(False)
        device.create_window(self._screen_center_x, self._screen_center_y, window=screen)

        tk.Label(
            screen,
            text="Choose",
            bg=SCREEN_BG,
            fg=INK,
            font=("TkDefaultFont", 14, "bold"),
        ).pack(pady=(10, 6))

        self._roulette_canvas = tk.Canvas(screen, width=92, height=92, bg=SCREEN_BG, highlightthickness=0)
        self._roulette_canvas.pack(pady=(6, 2))
        self._roulette_pet_id = int(random.SystemRandom().choice(config.PET_TYPES)["id"])
        self._draw_roulette_egg(self._roulette_pet_id)

        self._roulette_button = tk.Button(
            screen,
            text="Create",
            command=self._create_random_pet,
            width=10,
            **PIXEL_BUTTON_OPTIONS,
        )
        self._roulette_button.pack(pady=(8, 0))

    def _create_random_pet(self) -> None:
        if self._roulette_after_id is not None:
            return
        if self._roulette_button is not None:
            self._roulette_button.configure(state=tk.DISABLED)
        self._roulette_index = 0
        rng = random.SystemRandom()
        pet_ids = [int(pet["id"]) for pet in config.PET_TYPES]
        self._roulette_final_pet_id = int(rng.choice(pet_ids))
        final_index = pet_ids.index(self._roulette_final_pet_id)
        base_cycles = rng.randint(3, 5) * len(pet_ids)
        self._roulette_total_ticks = base_cycles + final_index + 1
        self._tick_pet_roulette()

    def _tick_pet_roulette(self) -> None:
        pet_ids = [int(pet["id"]) for pet in config.PET_TYPES]
        if not pet_ids:
            return
        self._roulette_pet_id = pet_ids[self._roulette_index % len(pet_ids)]
        self._draw_roulette_egg(self._roulette_pet_id)
        self._roulette_index += 1

        if self._roulette_index >= self._roulette_total_ticks:
            final_pet_id = self._roulette_pet_id
            self._roulette_after_id = None
            self.after(180, lambda: self._start_pet(final_pet_id))
            return

        delay = 45 + max(0, self._roulette_index - 12) * 12
        self._roulette_after_id = self.after(delay, self._tick_pet_roulette)

    def _draw_roulette_egg(self, pet_id: int) -> None:
        if self._roulette_canvas is None:
            return
        self._roulette_canvas.delete("all")
        colors = {
            1: ("#7DB7FF", "#D8ECFF"),
            2: ("#BFA6FF", "#EFE8FF"),
            3: ("#FF9CCC", "#FFE1EF"),
            4: ("#FF6F73", "#FFD6D8"),
            5: ("#7EDB8A", "#DFF8E4"),
        }
        body, shine = colors.get(pet_id, colors[1])
        self._roulette_canvas.create_oval(24, 16, 68, 76, fill=INK, outline="")
        self._roulette_canvas.create_oval(27, 19, 65, 73, fill=body, outline="")
        self._roulette_canvas.create_polygon(34, 28, 48, 21, 42, 36, fill=shine, outline="")

    def _start_pet(self, pet_id: int) -> None:
        self.stats = Stats()
        self.pet = Pet(pet_id, stats=self.stats)
        self.dust_manager = DustManager()
        self._reset_idle_controller()
        self.stats.on_change(lambda *_: self._refresh())
        self.stats.on_runaway(self._handle_runaway)
        self.pet.on_evolve(self._handle_evolve)
        self._status_var.set("")
        self._build_game_screen()
        self._register_game_timers()
        self._refresh()

    def _build_game_screen(self) -> None:
        self._clear()
        device = self._new_device()

        screen = tk.Frame(device, bg=SCREEN_BG, width=self._screen_width, height=self._screen_height)
        self.screen_frame = screen
        screen.pack_propagate(False)
        device.create_window(self._screen_center_x, self._screen_center_y, window=screen)

        hud = tk.Frame(screen, bg=SCREEN_BG, width=self._screen_width, height=34)
        self._hud_frame = hud
        hud.pack(fill="x", padx=4, pady=(4, 3))
        hud.pack_propagate(False)
        hud.grid_columnconfigure(0, weight=1, uniform="stats")
        hud.grid_columnconfigure(1, weight=1, uniform="stats")
        hud.grid_columnconfigure(2, weight=1, uniform="stats")
        hud.grid_columnconfigure(3, weight=0)

        hunger_column = tk.Frame(hud, bg=SCREEN_BG)
        affection_column = tk.Frame(hud, bg=SCREEN_BG)
        stress_column = tk.Frame(hud, bg=SCREEN_BG)
        hunger_column.grid(row=0, column=0, sticky="n")
        affection_column.grid(row=0, column=1, sticky="n")
        stress_column.grid(row=0, column=2, sticky="n")

        self._stat_meters = {
            "hunger": StatMeter(hunger_column, icon="hunger", fill="#F08B3E"),
            "affection": StatMeter(affection_column, icon="affection", fill="#F25F8C"),
            "stress": StatMeter(stress_column, icon="stress", fill="#FFD24A"),
        }
        self._stat_meters["hunger"].pack()
        self._stat_meters["affection"].pack()
        self._stat_meters["stress"].pack()
        status_column = tk.Frame(hud, bg=SCREEN_BG, width=54)
        status_column.grid(row=0, column=3, sticky="e", padx=(0, 1))
        status_column.grid_propagate(False)
        self._mood_icon = MoodIcon(status_column)
        self._mood_icon.pack(side="left")
        tk.Label(
            status_column,
            textvariable=self._stage_var,
            bg=SCREEN_BG,
            fg=INK,
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(2, 0))

        body = tk.Frame(screen, bg=SCREEN_BG)
        self._game_body_frame = body
        body.pack(fill="both", expand=True, padx=4, pady=(0, 0))
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0)
        body.grid_rowconfigure(0, weight=1)

        canvas_width = max(120, self._screen_width - SIDE_PANEL_WIDTH)
        canvas_height = max(90, self._screen_height - 54)
        self.canvas = tk.Canvas(body, width=canvas_width, height=canvas_height, bg=SCREEN_BG, highlightthickness=0, bd=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<ButtonPress-1>", self._handle_canvas_press)
        self.canvas.bind("<B1-Motion>", self._handle_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._handle_canvas_release)

        side_panel = tk.Frame(body, bg=SCREEN_BG, width=SIDE_PANEL_WIDTH, height=canvas_height)
        self._side_panel = side_panel
        side_panel.grid(row=0, column=1, sticky="n")
        side_panel.grid_propagate(False)

        button_panel = tk.Frame(side_panel, bg=SCREEN_BG)
        self._button_panel = button_panel
        button_panel.configure(height=canvas_height)
        button_panel.pack_propagate(False)
        button_panel.place(x=0, y=0, width=SIDE_PANEL_WIDTH, height=canvas_height)

        self._add_button(button_panel, "feed", "Feed", self._open_feed_popup)
        self._add_button(button_panel, "affection", "Care", self._open_affection_popup)
        self._add_button(button_panel, "clean", "Clean", self._clean)
        self._add_button(button_panel, "play", "Play", self._open_play_popup)

    def _add_button(
        self,
        parent: tk.Misc,
        action: str,
        text: str,
        command: Callable[[], None],
    ) -> None:
        image = self._get_button_image(action)
        button = tk.Button(
            parent,
            image=image,
            command=lambda: self._run_button_action(command),
            width=ACTION_BUTTON_WIDTH,
            height=ACTION_BUTTON_HEIGHT,
            padx=0,
            pady=0,
            highlightthickness=0,
            takefocus=False,
            **PIXEL_BUTTON_OPTIONS,
        )
        button.configure(bd=2)
        self._action_buttons[action] = button

    def _run_button_action(self, command: Callable[[], None]) -> None:
        if self._button_action_locked:
            return
        self._button_action_locked = True
        try:
            command()
        finally:
            self.after(350, self._unlock_button_actions)

    def _unlock_button_actions(self) -> None:
        self._button_action_locked = False

    def _get_button_image(self, action: str) -> tk.PhotoImage:
        image = self._button_images.get(action)
        if image is None:
            custom_path = config.BUTTONS_DIR / f"{action}.png"
            source = Image.open(custom_path).convert("RGBA") if custom_path.exists() else _action_icon(action)
            source.thumbnail((ACTION_BUTTON_WIDTH, ACTION_BUTTON_HEIGHT), Image.Resampling.NEAREST)
            image = self.asset_loader.to_photo_image(source)
            self._button_images[action] = image
        return image

    def _open_feed_popup(self) -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None or not self.pet.can_do("feed"):
            self._status_var.set("Locked")
            return
        self._hide_overlay()
        if self._food_choices_visible:
            self._clear_canvas_choices()
            self._refresh()
            return
        self._clear_canvas_choices()
        self._food_choices_visible = True
        self._schedule_choice_timeout()
        self._refresh()

    def _open_affection_popup(self) -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None:
            return
        if not (self.pet.can_do("pet") or self.pet.can_do("hug")):
            self._status_var.set("Locked")
            return
        self._hide_overlay()
        if self._affection_choices_visible:
            self._clear_canvas_choices()
            self._refresh()
            return
        self._clear_canvas_choices()
        self._affection_choices_visible = True
        self._schedule_choice_timeout()
        self._refresh()

    def _open_play_popup(self) -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None or not self.pet.can_do("play"):
            self._status_var.set("Locked")
            return
        self._hide_overlay()
        if self._play_choices_visible:
            self._clear_canvas_choices()
            self._refresh()
            return
        self._clear_canvas_choices()
        self._play_choices_visible = True
        self._schedule_choice_timeout()
        self._refresh()

    def _feed(self, food_type: str) -> None:
        if self.pet is None or self.stats is None or not self.pet.can_do("feed"):
            self._status_var.set("Locked")
            return
        self._interrupt_idle()
        self._food_choices_visible = False
        self._food_choice_boxes.clear()
        self.stats.feed(food_type)
        self.pet.record_meal()
        self._show_floating_message(f"{self.pet.name} ate.")
        self._refresh()

    def _affection(self, action: str) -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None or not self.pet.can_do(action):
            self._status_var.set("Locked")
            return
        self._interrupt_idle()
        self._affection_choices_visible = False
        self._affection_choice_boxes.clear()
        if self.stats.do_affection_action(action):
            self.pet.record_affection()
            self._show_floating_message("", heart=True)
            self._start_jump()
        else:
            self._show_floating_message("Too stressed")
        self._refresh()

    def _play_minigame(self, game_type: str = "timing") -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None or not self.pet.can_do("play"):
            self._status_var.set("Locked")
            self._clear_canvas_choices()
            self._refresh()
            return
        self._interrupt_idle()
        self._clear_canvas_choices()
        self._minigame_type = game_type
        self._show_minigame_overlay()

    def _clear_minigame(self) -> None:
        if self.pet is None or self.stats is None:
            return
        if self.stats.do_affection_action("play"):
            self.pet.record_affection()
            self._show_floating_message(f"{self.pet.name} had fun.")
        self._refresh()

    def _show_overlay(self) -> tk.Frame | None:
        if self.screen_frame is None:
            return None
        self._hide_overlay()
        frame = tk.Frame(self.screen_frame, bg=SCREEN_BG, width=self._screen_width, height=self._screen_height)
        frame.place(x=0, y=0, width=self._screen_width, height=self._screen_height)
        frame.pack_propagate(False)
        self._overlay_frame = frame
        return frame

    def _hide_overlay(self) -> None:
        if self._minigame_after_id is not None:
            try:
                self.after_cancel(self._minigame_after_id)
            except tk.TclError:
                pass
            self._minigame_after_id = None
        if self._overlay_frame is not None:
            self._overlay_frame.destroy()
        self._overlay_frame = None
        self._minigame_canvas = None

    def _show_feed_overlay(self) -> None:
        frame = self._show_overlay()
        if frame is None:
            return
        tk.Label(
            frame,
            text="Choose food",
            bg=SCREEN_BG,
            fg=INK,
            font=("TkDefaultFont", 12, "bold"),
        ).pack(pady=(28, 14))
        row = tk.Frame(frame, bg=SCREEN_BG)
        row.pack()
        tk.Button(row, image=self._get_button_image("feed"), command=lambda: self._choose_food("meat"), width=34, height=32, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=4)
        tk.Button(row, image=self._get_button_image("cookie"), command=lambda: self._choose_food("cookie"), width=34, height=32, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=4)
        tk.Button(frame, text="Back", command=self._hide_overlay, width=8, **PIXEL_BUTTON_OPTIONS).pack(pady=(14, 0))

    def _choose_food(self, food_type: str) -> None:
        self._hide_overlay()
        self._feed(food_type)

    def _show_minigame_overlay(self) -> None:
        frame = self._show_overlay()
        if frame is None:
            return
        self._minigame_bar_pos = 0.0
        self._minigame_bar_direction = 1
        self._minigame_success = 0
        self._minigame_attempts = 0
        self._minigame_pick_boxes.clear()
        self._minigame_status.set(self._minigame_status_text())

        tk.Label(
            frame,
            textvariable=self._minigame_status,
            bg=SCREEN_BG,
            fg=INK,
            font=("TkDefaultFont", 10, "bold"),
        ).pack(pady=(12, 4))
        self._minigame_canvas = tk.Canvas(frame, width=max(220, self._screen_width - 24), height=90, bg=SCREEN_BG, highlightthickness=0)
        self._minigame_canvas.pack()
        self._minigame_canvas.bind("<Button-1>", self._judge_minigame)

        row = tk.Frame(frame, bg=SCREEN_BG)
        row.pack(pady=(6, 0))
        if self._minigame_type == "timing":
            tk.Button(row, text="Hit", command=self._judge_minigame, width=7, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=3)
        tk.Button(row, text="Back", command=self._hide_overlay, width=7, **PIXEL_BUTTON_OPTIONS).pack(side="left", padx=3)
        if self._minigame_type == "timing":
            self._tick_minigame()
        else:
            self._reset_minigame_round()
            self._draw_minigame()

    def _tick_minigame(self) -> None:
        if self._minigame_canvas is None:
            return
        if self._minigame_type != "timing":
            return
        bar_width = max(160, int(self._minigame_canvas.cget("width")) - 42)
        self._minigame_bar_pos += self._minigame_bar_direction * config.MINIGAME_BAR_SPEED
        if self._minigame_bar_pos <= 0:
            self._minigame_bar_pos = 0
            self._minigame_bar_direction = 1
        elif self._minigame_bar_pos >= bar_width:
            self._minigame_bar_pos = bar_width
            self._minigame_bar_direction = -1
        self._draw_minigame()
        self._minigame_after_id = self.after(30, self._tick_minigame)

    def _draw_minigame(self) -> None:
        if self._minigame_canvas is None:
            return
        canvas = self._minigame_canvas
        canvas.delete("all")
        if self._minigame_type == "target":
            x, y = self._minigame_target
            canvas.create_oval(x - 14, y - 14, x + 14, y + 14, fill="#FFD86B", outline=INK, width=2)
            canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill="#F25F8C", outline="")
            return
        if self._minigame_type == "pick":
            self._minigame_pick_boxes.clear()
            box_w = 46
            gap = 18
            start_x = (int(canvas.cget("width")) - box_w * 3 - gap * 2) // 2
            y = 24
            for index in range(3):
                x = start_x + index * (box_w + gap)
                self._minigame_pick_boxes[index] = (x, y, x + box_w, y + 42)
                fill = "#FFE3EF" if index != self._minigame_pick_answer else "#FFFFFF"
                canvas.create_rectangle(x, y, x + box_w, y + 42, fill=fill, outline=INK, width=1)
                canvas.create_text(x + box_w // 2, y + 21, text="?", fill=INK, font=("TkDefaultFont", 16, "bold"))
            return
        bar_width = max(160, int(canvas.cget("width")) - 42)
        x = 20
        y = 24
        zone_width = bar_width * config.MINIGAME_SUCCESS_ZONE
        zone_start = (bar_width - zone_width) / 2
        canvas.create_rectangle(x, y, x + bar_width, y + 24, fill="#FFD3D3", outline=INK)
        canvas.create_rectangle(x + zone_start, y, x + zone_start + zone_width, y + 24, fill="#79D979", outline="")
        canvas.create_rectangle(x + self._minigame_bar_pos - 3, y - 7, x + self._minigame_bar_pos + 3, y + 31, fill=INK, outline="")

    def _judge_minigame(self, event: tk.Event | None = None) -> None:
        if self._minigame_canvas is None:
            return
        self._minigame_attempts += 1

        success = False
        if self._minigame_type == "timing":
            bar_width = max(160, int(self._minigame_canvas.cget("width")) - 42)
            zone_width = bar_width * config.MINIGAME_SUCCESS_ZONE
            zone_start = (bar_width - zone_width) / 2
            success = zone_start <= self._minigame_bar_pos <= zone_start + zone_width
        elif self._minigame_type == "target" and event is not None:
            target_x, target_y = self._minigame_target
            dx = event.x - target_x
            dy = event.y - target_y
            success = dx * dx + dy * dy <= 16 * 16
        elif self._minigame_type == "pick" and event is not None:
            for index, (left, top, right, bottom) in self._minigame_pick_boxes.items():
                if left <= event.x <= right and top <= event.y <= bottom:
                    success = index == self._minigame_pick_answer
                    break

        if success:
            self._minigame_success += 1
            self._minigame_canvas.configure(bg="#DDF8D8")
            if self._minigame_success >= config.MINIGAME_ROUNDS:
                self._hide_overlay()
                self._clear_minigame()
                return
            self._reset_minigame_round()
        else:
            self._minigame_canvas.configure(bg="#FFDADA")
        self.after(120, lambda: self._minigame_canvas is not None and self._minigame_canvas.configure(bg=SCREEN_BG))
        if self._minigame_attempts >= config.MINIGAME_MAX_ATTEMPTS:
            self._status_var.set("Maybe later")
            self._hide_overlay()
            return
        if self._minigame_type != "timing":
            self._draw_minigame()
        self._minigame_status.set(self._minigame_status_text())

    def _reset_minigame_round(self) -> None:
        if self._minigame_canvas is None:
            return
        width = int(self._minigame_canvas.cget("width"))
        height = int(self._minigame_canvas.cget("height"))
        if self._minigame_type == "target":
            self._minigame_target = (
                random.randint(28, max(28, width - 28)),
                random.randint(28, max(28, height - 28)),
            )
        elif self._minigame_type == "pick":
            self._minigame_pick_answer = random.randint(0, 2)

    def _minigame_status_text(self) -> str:
        labels = {"timing": "Timing", "target": "Touch", "pick": "Find"}
        return f"{labels.get(self._minigame_type, 'Game')} {self._minigame_success}/{config.MINIGAME_ROUNDS}  Try {self._minigame_attempts}/{config.MINIGAME_MAX_ATTEMPTS}"

    def _show_game_over_overlay(self) -> None:
        frame = self._show_overlay()
        if frame is None:
            return
        tk.Label(
            frame,
            text="Ran away",
            bg=SCREEN_BG,
            fg=INK,
            font=("TkDefaultFont", 14, "bold"),
        ).pack(pady=(44, 10))
        tk.Button(frame, text="Restart", command=self._restart_from_game_over, width=10, **PIXEL_BUTTON_OPTIONS).pack()

    def _restart_from_game_over(self) -> None:
        self.save_manager.delete()
        self._show_pet_select()

    def _clean(self) -> None:
        if self._effect_locked:
            return
        if self.pet is None or self.stats is None or not self.pet.can_do("clean"):
            self._status_var.set("Locked")
            return
        self._interrupt_idle()
        self._clear_canvas_choices()
        if self.dust_manager is not None and self.canvas is not None:
            for dust in self.dust_manager.remove_all():
                self._delete_dust_items(dust)
        self.stats.do_affection_action("clean")
        self.pet.record_care()
        self._show_floating_message("Cleaned")
        self._refresh()

    def _spawn_dust(self) -> None:
        dust = self._spawn_valid_dust()
        if dust is not None:
            self._draw_dust(dust)

    def _spawn_valid_dust(self) -> Dust | None:
        if self.canvas is None or self.dust_manager is None:
            return None
        if self.pet is None or self.pet.stage == "egg":
            return None
        width = int(self.canvas.cget("width"))
        height = int(self.canvas.cget("height"))
        for _ in range(20):
            dust = self.dust_manager.spawn(width, height)
            if not self._dust_overlaps_pet_too_much(dust) and not self._dust_overlaps_existing(dust):
                return dust
            self.dust_manager.dust_list.remove(dust)
        return None

    def _handle_canvas_press(self, event: tk.Event) -> None:
        self._drag_start = (event.x, event.y)
        self._drag_offset = (0, 0)

    def _handle_canvas_drag(self, event: tk.Event) -> None:
        if self._effect_locked or self.pet is None or self.pet.stage == "egg":
            return
        start = self._drag_start or (event.x, event.y)
        dx = max(-18, min(18, event.x - start[0]))
        dy = max(-18, min(18, event.y - start[1]))
        self._drag_offset = (dx, dy)
        self._refresh()

    def _handle_canvas_release(self, event: tk.Event) -> None:
        if self._effect_locked:
            return
        if self.canvas is None:
            return

        if self._food_choices_visible:
            for food_type, (left, top, right, bottom) in self._food_choice_boxes.items():
                if left <= event.x <= right and top <= event.y <= bottom:
                    self._choose_food(food_type)
                    return
            self._food_choices_visible = False
            self._food_choice_boxes.clear()
            self._drag_offset = (0, 0)
            self._refresh()
            return

        if self._affection_choices_visible:
            for action, (left, top, right, bottom) in self._affection_choice_boxes.items():
                if left <= event.x <= right and top <= event.y <= bottom:
                    if self.pet is None or not self.pet.can_do(action):
                        self._status_var.set("Locked")
                        self._clear_canvas_choices()
                        self._refresh()
                        return
                    self._affection(action)
                    return
            self._affection_choices_visible = False
            self._affection_choice_boxes.clear()
            self._drag_offset = (0, 0)
            self._refresh()
            return

        if self._play_choices_visible:
            for game_type, (left, top, right, bottom) in self._play_choice_boxes.items():
                if left <= event.x <= right and top <= event.y <= bottom:
                    self._clear_canvas_choices()
                    self._play_minigame(game_type)
                    return
            self._play_choices_visible = False
            self._play_choice_boxes.clear()
            self._drag_offset = (0, 0)
            self._refresh()
            return

        if self.dust_manager is not None and self.pet is not None and self.pet.can_do("clean"):
            dust = self.dust_manager.remove_at(event.x, event.y)
            if dust is not None:
                self._interrupt_idle()
                self._delete_dust_items(dust)
                if self.stats is not None:
                    self.stats.do_affection_action("clean")
                self.pet.record_care()
                self._show_floating_message("Cleaned")
                self._refresh()
                return

        if self.pet is None:
            return

        start = self._drag_start or (event.x, event.y)
        dx = abs(event.x - start[0])
        dy = abs(event.y - start[1])
        self._drag_offset = (0, 0)
        if dx + dy >= 18 and self.pet.can_do("hug"):
            self._affection("hug")
        elif self.pet.can_do("pet"):
            self._affection("pet")
        self._refresh()

    def _handle_canvas_click(self, event: tk.Event) -> None:
        if self._effect_locked:
            return
        self._handle_canvas_press(event)
        self._handle_canvas_release(event)

    def _animate_idle(self) -> None:
        if self.pet is None:
            return
        if self.pet.stage == "egg":
            self._bob_index = (self._bob_index + 1) % 4
        elif self.idle_controller is not None:
            self.idle_controller.tick_frame(FRAME_INTERVAL_MS)
        else:
            self._bob_index = (self._bob_index + 1) % 4
        self._refresh()

    def _tick_second(self) -> None:
        if self.pet is None:
            return
        evolved = self.pet.tick_growth(1)
        if self.idle_controller is not None and self.stats is not None:
            self.idle_controller.tick_switch(self.stats, 1)
        if self._full_indicator_until > 0:
            self._full_indicator_until -= 1
        if self._floating_message_until > 0:
            self._floating_message_until -= 1
            if self._floating_message_until <= 0:
                self._floating_message = ""
                self._floating_heart = False
        if self.dust_manager is not None and self.canvas is not None and self.pet.stage != "egg":
            width = int(self.canvas.cget("width"))
            height = int(self.canvas.cget("height"))
            dust = self.dust_manager.tick_spawn(width, height, 1)
            if dust is not None:
                if not self._dust_overlaps_pet_too_much(dust) and not self._dust_overlaps_existing(dust):
                    self._draw_dust(dust)
                else:
                    self.dust_manager.dust_list.remove(dust)
                    replacement = self._spawn_valid_dust()
                    if replacement is not None:
                        self._draw_dust(replacement)
        if not evolved and self.stats is not None and self.pet.stage != "egg":
            if self.pet.stage_elapsed % config.scaled_seconds(config.HUNGER_DECREASE_INTERVAL) == 0:
                self.stats.tick_hunger()
            if self.pet.stage_elapsed % config.scaled_seconds(config.STARVING_TICK_INTERVAL) == 0:
                self.stats.tick_starving()
            if self.pet.stage_elapsed % config.scaled_seconds(config.STRESS_TICK_INTERVAL) == 0:
                dust_count = self.dust_manager.count if self.dust_manager is not None else 0
                self.stats.tick_stress(dust_count)
        self._refresh()

    def _handle_evolve(self, pet: Pet, old_stage: str, new_stage: str) -> None:
        self._show_floating_message("Evolved")
        self._reset_idle_controller()
        self._refresh()
        self._play_evolve_effect()
        self.save_game()
        self.log_manager.save_snapshot("hatch" if old_stage == "egg" else "levelup", pet, self.stats)

    def _handle_runaway(self) -> None:
        self._status_var.set("Ran away")
        self._effect_locked = True
        if self.pet is not None and self.stats is not None:
            self.log_manager.save_snapshot("runaway", self.pet, self.stats)
        self.save_manager.delete()
        self._show_game_over_overlay()

    def _refresh(self) -> None:
        if self.pet is None or self.stats is None:
            return

        if self._stat_meters:
            self._stat_meters["hunger"].draw(self.stats.hunger)
            self._stat_meters["affection"].draw(self.stats.affection)
            self._stat_meters["stress"].draw(self.stats.stress)
        if self._hud_frame is not None:
            if self.pet.stage == "egg":
                if self._hud_frame.winfo_manager() == "pack":
                    self._hud_frame.pack_forget()
            elif self._hud_frame.winfo_manager() != "pack":
                pack_options = {"fill": "x", "padx": 4, "pady": (4, 3)}
                if self._game_body_frame is not None and self._game_body_frame.winfo_manager() == "pack":
                    pack_options["before"] = self._game_body_frame
                self._hud_frame.pack(**pack_options)
        self._stage_var.set(self.pet.stage)
        self._mood_var.set(self.stats.mood)
        if self._mood_icon is not None:
            self._mood_icon.draw(self.stats.mood)

        if self.canvas is not None:
            target_canvas_height = (
                max(160, self._screen_height - 12)
                if self.pet.stage == "egg"
                else max(120, self._screen_height - 48)
            )
            if int(self.canvas.cget("height")) != target_canvas_height:
                self.canvas.configure(height=target_canvas_height)
            if self._side_panel is not None and int(self._side_panel.cget("height")) != target_canvas_height:
                self._side_panel.configure(height=target_canvas_height)
            if self._button_panel is not None:
                button_panel_height = max(ACTION_BUTTON_HEIGHT, target_canvas_height - 43)
                if int(self._button_panel.cget("height")) != button_panel_height:
                    self._button_panel.configure(height=button_panel_height)
                    self._button_panel.place_configure(height=button_panel_height)

            self.canvas.delete("pet")
            self.canvas.delete("pet-overlay")
            self.canvas.delete("scene-background")
            self.canvas.delete("feed-choice")
            self.canvas.delete("affection-choice")
            self.canvas.delete("play-choice")
            self.canvas.delete("full-indicator")
            self.canvas.delete("floating-message")
            self.canvas.delete("floating-heart")
            self._draw_scene_background()
            if self.idle_controller is not None:
                source_image = self.idle_controller.get_current_image()
                offset_x, offset_y = self.idle_controller.get_offset()
            else:
                source_image = self.asset_loader.load_sprite(self.pet.type_id, stage=self.pet.stage)
                offset_x, offset_y = 0, (0, -5, 0, 5)[self._bob_index]

            if self.pet.stage == "egg" and not self._has_stage_sprite("egg"):
                source_image = _fallback_egg_image(self.pet.type_id)
                offset_x, offset_y = 0, (0, -5, 0, 5)[self._bob_index]

            canvas_height = int(self.canvas.cget("height"))
            if self.pet.stage == "egg":
                max_size = max(32, min(64, canvas_height - 8))
            else:
                max_size = 108
            max_size = int(max_size * self._evolve_scale)
            sprite = _contain_image(source_image, max_size, max_size)
            if self.pet.stage != "egg" and self.dust_manager is not None:
                sprite = _apply_dirt_overlay(sprite, self.dust_manager.count)
            visible_offset_x, visible_offset_y = _visible_center_offset(sprite)
            self._sprite_image = self.asset_loader.to_photo_image(sprite)
            if self.pet.stage == "egg":
                bounce = (0, -8, -3, 6)[self._bob_index]
                min_y = max_size // 2 + 4
                max_y = canvas_height - max_size // 2 - 4
                pet_y = max(min_y, min(max_y, canvas_height // 2 + bounce))
                offset_y = 0
            else:
                pet_y = min(canvas_height - max_size // 2 - 4, canvas_height // 2 + PET_VISUAL_Y_OFFSET)
            jump_y = self._jump_frames.pop(0) if self._jump_frames else 0
            pet_x = int(self.canvas.cget("width")) // 2
            drag_x, drag_y = self._drag_offset
            self.canvas.create_image(
                pet_x + offset_x + visible_offset_x + drag_x,
                pet_y + offset_y + visible_offset_y + drag_y + jump_y,
                image=self._sprite_image,
                tags=("pet",),
            )
            if self.idle_controller is not None:
                overlay = self.idle_controller.get_overlay_text()
                if overlay:
                    self.canvas.create_text(
                        min(int(self.canvas.cget("width")) - 36, pet_x + 54),
                        max(16, pet_y - 48),
                        text=overlay,
                        fill=INK,
                        font=("TkDefaultFont", 10, "bold"),
                        tags=("pet-overlay",),
                    )
            if self._floating_message:
                self.canvas.create_text(
                    int(self.canvas.cget("width")) // 2,
                    18,
                    text=self._floating_message,
                    fill=INK,
                    font=("TkDefaultFont", 10, "bold"),
                    tags=("floating-message",),
                )
            if self._floating_heart:
                self._draw_heart_bubble()
            if self.stats.hunger >= config.STAT_MAX:
                if self._full_indicator_until <= 0:
                    self._full_indicator_until = 3
                if self._full_indicator_until > 0:
                    self._draw_full_indicator()
            if self._food_choices_visible:
                self._draw_food_choices()
            if self._affection_choices_visible:
                self._draw_affection_choices()
            if self._play_choices_visible:
                self._draw_play_choices()

        self._layout_action_buttons()

        if not self._status_var.get():
            self._status_var.set("Hatching" if self.pet.stage == "egg" else f"{self.pet.name}")

    def _layout_action_buttons(self) -> None:
        if self.pet is None or self._button_panel is None:
            return

        for button in self._action_buttons.values():
            button.grid_forget()
        for row in range(8):
            self._button_panel.grid_rowconfigure(row, weight=0)
        self._button_panel.grid_columnconfigure(0, weight=1)

        visible_buttons = [
            button
            for action, button in self._action_buttons.items()
            if self._action_available(action)
        ]
        if not visible_buttons:
            return

        last_index = len(visible_buttons) - 1
        for index, button in enumerate(visible_buttons):
            self._button_panel.grid_rowconfigure(index, weight=1, uniform="action-buttons")
            sticky = "n" if index == 0 else "s" if index == last_index else ""
            button.configure(state=tk.NORMAL, width=ACTION_BUTTON_WIDTH, height=ACTION_BUTTON_HEIGHT)
            button.grid(row=index, column=0, padx=0, pady=0, sticky=sticky)

    def _action_available(self, action: str) -> bool:
        if self.pet is None:
            return False
        if action == "affection":
            return self.pet.can_do("pet") or self.pet.can_do("hug")
        return self.pet.can_do(action)

    def _show_floating_message(self, message: str, seconds: int = 2, *, heart: bool = False) -> None:
        self._floating_message = message
        self._floating_message_until = max(1, int(seconds))
        self._floating_heart = heart

    def _start_jump(self) -> None:
        self._jump_frames = [-8, -14, -8, 0, -5, 0]
        self._tick_jump()

    def _tick_jump(self) -> None:
        if not self._jump_frames:
            return
        self._refresh()
        self.after(80, self._tick_jump)

    def _clear_canvas_choices(self) -> None:
        if self._choice_after_id is not None:
            try:
                self.after_cancel(self._choice_after_id)
            except tk.TclError:
                pass
            self._choice_after_id = None
        self._food_choices_visible = False
        self._food_choice_boxes.clear()
        self._affection_choices_visible = False
        self._affection_choice_boxes.clear()
        self._play_choices_visible = False
        self._play_choice_boxes.clear()

    def _schedule_choice_timeout(self) -> None:
        if self._choice_after_id is not None:
            try:
                self.after_cancel(self._choice_after_id)
            except tk.TclError:
                pass
        self._choice_after_id = self.after(3000, self._expire_canvas_choices)

    def _expire_canvas_choices(self) -> None:
        self._choice_after_id = None
        self._food_choices_visible = False
        self._food_choice_boxes.clear()
        self._affection_choices_visible = False
        self._affection_choice_boxes.clear()
        self._play_choices_visible = False
        self._play_choice_boxes.clear()
        self._refresh()

    def _draw_scene_background(self) -> None:
        if self.canvas is None:
            return
        width = int(self.canvas.cget("width"))
        height = int(self.canvas.cget("height"))
        horizon = max(42, int(height * 0.58))
        self.canvas.create_rectangle(0, 0, width, horizon, fill="#BDEBFF", outline="", tags=("scene-background",))
        self.canvas.create_rectangle(0, horizon, width, height, fill="#86D36B", outline="", tags=("scene-background",))

        for x in range(0, width + 8, 16):
            color = "#75C65C" if (x // 16) % 2 == 0 else "#9DE07D"
            self.canvas.create_rectangle(x, horizon + 3, x + 8, height, fill=color, outline="", tags=("scene-background",))

        for x in range(6, width, 26):
            y = horizon + 12 + (x * 7) % max(12, height - horizon - 18)
            self.canvas.create_rectangle(x, y, x + 3, y + 8, fill="#4FA947", outline="", tags=("scene-background",))
            self.canvas.create_rectangle(x + 3, y + 3, x + 7, y + 6, fill="#F7E66A", outline="", tags=("scene-background",))

        self.canvas.create_rectangle(18, 20, 38, 32, fill="#FFFFFF", outline="", tags=("scene-background",))
        self.canvas.create_rectangle(30, 14, 54, 32, fill="#FFFFFF", outline="", tags=("scene-background",))
        self.canvas.create_rectangle(width - 64, 28, width - 38, 42, fill="#FFFFFF", outline="", tags=("scene-background",))
        self.canvas.tag_lower("scene-background")

    def _draw_food_choices(self) -> None:
        if self.canvas is None:
            return

        width = int(self.canvas.cget("width"))
        height = int(self.canvas.cget("height"))
        box_size = 38
        gap = 12
        total_width = box_size * 2 + gap
        left = max(8, (width - total_width) // 2)
        top = max(8, height - box_size - 12)
        self._food_choice_boxes.clear()

        for food_type, x in (("meat", left), ("cookie", left + box_size + gap)):
            right = x + box_size
            bottom = top + box_size
            self._food_choice_boxes[food_type] = (x, top, right, bottom)
            self.canvas.create_rectangle(x, top, right, bottom, fill="#FFE3EF", outline="#D86AA0", width=1, tags=("feed-choice",))
            if food_type == "meat":
                self.canvas.create_rectangle(x + 8, top + 17, x + 22, top + 25, fill="#D86B2A", outline=INK, width=1, tags=("feed-choice",))
                self.canvas.create_rectangle(x + 19, top + 11, x + 31, top + 18, fill="#F5B45C", outline=INK, width=1, tags=("feed-choice",))
            else:
                self.canvas.create_rectangle(x + 10, top + 12, x + 28, top + 28, fill="#E6B35A", outline=INK, width=1, tags=("feed-choice",))
                for dx, dy in ((14, 16), (23, 15), (18, 23)):
                    self.canvas.create_rectangle(x + dx, top + dy, x + dx + 2, top + dy + 2, fill="#9C5A2E", outline="", tags=("feed-choice",))

    def _draw_affection_choices(self) -> None:
        if self.canvas is None or self.pet is None:
            return

        available = ["pet", "hug"]

        width = int(self.canvas.cget("width"))
        height = int(self.canvas.cget("height"))
        box_size = 34
        gap = 8
        total_width = len(available) * box_size + max(0, len(available) - 1) * gap
        left = max(8, (width - total_width) // 2)
        top = max(8, height - box_size - 12)
        self._affection_choice_boxes.clear()

        for index, action in enumerate(available):
            x = left + index * (box_size + gap)
            right = x + box_size
            bottom = top + box_size
            self._affection_choice_boxes[action] = (x, top, right, bottom)
            is_enabled = self.pet.can_do(action)
            fill = "#FFE3EF" if is_enabled else "#E6E0E0"
            outline = "#D86AA0" if is_enabled else "#B8A8A8"
            self.canvas.create_rectangle(x, top, right, bottom, fill=fill, outline=outline, width=1, tags=("affection-choice",))
            if action == "pet":
                self.canvas.create_rectangle(x + 9, top + 12, x + 14, top + 23, fill="#FFD7B5", outline=INK, width=1, tags=("affection-choice",))
                self.canvas.create_rectangle(x + 15, top + 8, x + 19, top + 24, fill="#FFD7B5", outline=INK, width=1, tags=("affection-choice",))
                self.canvas.create_rectangle(x + 20, top + 10, x + 24, top + 23, fill="#FFD7B5", outline=INK, width=1, tags=("affection-choice",))
            else:
                self.canvas.create_rectangle(x + 8, top + 9, x + 14, top + 21, fill="#FFD7B5", outline=INK, width=1, tags=("affection-choice",))
                self.canvas.create_rectangle(x + 20, top + 9, x + 26, top + 21, fill="#FFD7B5", outline=INK, width=1, tags=("affection-choice",))
                self.canvas.create_rectangle(x + 13, top + 18, x + 21, top + 26, fill="#F25F8C", outline=INK, width=1, tags=("affection-choice",))

    def _draw_play_choices(self) -> None:
        if self.canvas is None or self.pet is None:
            return

        games = [("timing", "bar"), ("target", "tap"), ("pick", "find")]
        width = int(self.canvas.cget("width"))
        height = int(self.canvas.cget("height"))
        box_size = 34
        gap = 8
        total_width = len(games) * box_size + max(0, len(games) - 1) * gap
        left = max(8, (width - total_width) // 2)
        top = max(8, height - box_size - 12)
        self._play_choice_boxes.clear()

        for index, (game_type, _label) in enumerate(games):
            x = left + index * (box_size + gap)
            right = x + box_size
            bottom = top + box_size
            self._play_choice_boxes[game_type] = (x, top, right, bottom)
            self.canvas.create_rectangle(x, top, right, bottom, fill="#FFE3EF", outline="#D86AA0", width=1, tags=("play-choice",))
            if game_type == "timing":
                self.canvas.create_rectangle(x + 7, top + 13, x + 27, top + 21, fill="#75C7FF", outline=INK, width=1, tags=("play-choice",))
                self.canvas.create_rectangle(x + 14, top + 10, x + 20, top + 24, fill="#2F2A28", outline="", tags=("play-choice",))
            elif game_type == "target":
                self.canvas.create_oval(x + 8, top + 8, x + 26, top + 26, fill="#FFD86B", outline=INK, width=1, tags=("play-choice",))
                self.canvas.create_oval(x + 14, top + 14, x + 20, top + 20, fill="#F25F8C", outline="", tags=("play-choice",))
            else:
                self.canvas.create_rectangle(x + 8, top + 9, x + 26, top + 25, fill="#FFFFFF", outline=INK, width=1, tags=("play-choice",))
                self.canvas.create_text(x + 17, top + 17, text="?", fill=INK, font=("TkDefaultFont", 10, "bold"), tags=("play-choice",))

    def _draw_heart_bubble(self) -> None:
        if self.canvas is None:
            return
        width = int(self.canvas.cget("width"))
        left = max(8, width - 58)
        top = 12
        right = left + 42
        bottom = top + 34
        self.canvas.create_oval(left, top, right, bottom, fill="#FFFFFF", outline="", tags=("floating-heart",))
        self.canvas.create_polygon(
            left + 12,
            top + 15,
            left + 12,
            top + 10,
            left + 17,
            top + 8,
            left + 21,
            top + 12,
            left + 25,
            top + 8,
            left + 30,
            top + 10,
            left + 30,
            top + 15,
            left + 21,
            top + 25,
            fill="#F25F8C",
            outline=INK,
            tags=("floating-heart",),
        )

    def _reset_idle_controller(self) -> None:
        if self.pet is None:
            self.idle_controller = None
            return
        frames = {
            action: self.asset_loader.load_idle_frames(self.pet.type_id, action, self.pet.stage)
            for action in config.IDLE_ACTIONS
        }
        self.idle_controller = IdleController(frames)

    def _interrupt_idle(self) -> None:
        if self.idle_controller is not None:
            self.idle_controller.interrupt()

    def _play_evolve_effect(self, frame: int = 0, message: str = "") -> None:
        if self.canvas is None:
            return
        self._effect_locked = True
        self.canvas.delete("evolve-effect")
        if frame >= 8:
            self._effect_locked = False
            self._evolve_scale = 1.0
            self.canvas.delete("evolve-effect")
            self._refresh()
            return

        center_x = int(self.canvas.cget("width")) // 2
        center_y = int(self.canvas.cget("height")) // 2
        points = (
            (-42, -26),
            (-20, -44),
            (18, -42),
            (44, -18),
            (38, 28),
            (8, 46),
            (-34, 34),
            (-50, 6),
        )
        colors = ("#FFFFFF", "#FFF07A", "#FFD24A")
        scale = 1 + frame * 2
        self._evolve_scale = (1.0, 1.08, 1.16, 1.22, 1.16, 1.08, 1.03, 1.0)[frame]
        self._refresh()

        for index, (dx, dy) in enumerate(points):
            x = center_x + dx + (dx // max(1, abs(dx))) * scale if dx else center_x
            y = center_y + dy + (dy // max(1, abs(dy))) * scale if dy else center_y
            color = colors[(frame + index) % len(colors)]
            self.canvas.create_rectangle(
                x - 2,
                y - 9,
                x + 2,
                y + 9,
                fill=color,
                outline=INK,
                tags=("evolve-effect",),
            )
            self.canvas.create_rectangle(
                x - 9,
                y - 2,
                x + 9,
                y + 2,
                fill=color,
                outline=INK,
                tags=("evolve-effect",),
            )

        if message:
            self.canvas.create_text(
                center_x,
                max(14, center_y - 58),
                text=message,
                fill=INK,
                font=("TkDefaultFont", 12, "bold"),
                tags=("evolve-effect",),
            )

        self.after(110, lambda: self._play_evolve_effect(frame + 1, message))

    def _register_game_timers(self) -> None:
        self.timer_manager.cancel_all()
        self.timer_manager.register("idle_frame", FRAME_INTERVAL_MS / 1000, self._animate_idle, use_debug_scale=False)
        self.timer_manager.register("game_tick", 1, self._tick_second)
        self.timer_manager.register("autosave", 300, self.save_game)
        self.timer_manager.register("log_daily", 86400, self._save_daily_log)

    def _try_load_saved_game(self) -> bool:
        data = self.save_manager.load()
        if not data:
            return False
        try:
            stats = Stats.from_dict(data.get("stats", {}))
            if stats.stress >= config.MOOD_BAD:
                self.save_manager.delete()
                return False
            pet = Pet.from_dict(data.get("pet", {}), stats=stats)
            dust = DustManager.from_dict(data.get("dust", {}))
        except (TypeError, ValueError):
            return False

        self.stats = stats
        self.pet = pet
        self.dust_manager = dust
        self._reset_idle_controller()
        self.stats.on_change(lambda *_: self._refresh())
        self.stats.on_runaway(self._handle_runaway)
        self.pet.on_evolve(self._handle_evolve)
        self._build_game_screen()
        self._register_game_timers()
        self._redraw_all_dust()
        self._refresh()
        return True

    def save_game(self) -> None:
        self.save_manager.save(
            pet=self.pet,
            stats=self.stats,
            dust_manager=self.dust_manager,
            timers=self.timer_manager.to_dict(),
        )

    def _save_daily_log(self) -> None:
        if self.pet is not None and self.stats is not None:
            self.log_manager.save_snapshot("daily", self.pet, self.stats)

    def _has_stage_sprite(self, stage: str) -> bool:
        if self.pet is None:
            return False
        pet_name = self.pet.name
        exact_path = config.SPRITES_DIR / f"{self.pet.type_id}{pet_name}_{stage}.png"
        if exact_path.exists():
            return True
        return any(config.SPRITES_DIR.glob(f"{self.pet.type_id}*_{stage}.png"))

    def _draw_dust(self, dust: Dust) -> None:
        if self.canvas is None or self.dust_manager is None:
            return
        item_ids = draw_dust(self.canvas, dust.x, dust.y, f"dust-{dust.id}")
        self.dust_manager.attach_items(dust.id, item_ids)

    def _delete_dust_items(self, dust: Dust) -> None:
        if self.canvas is None:
            return
        for item_id in dust.item_ids:
            self.canvas.delete(item_id)

    def _dust_overlaps_pet_too_much(self, dust: Dust) -> bool:
        if self.canvas is None or self.pet is None:
            return False

        dust_half = config.DUST_SIZE // 2
        dust_box = (
            dust.x - dust_half,
            dust.y - dust_half,
            dust.x + dust_half,
            dust.y + dust_half,
        )

        canvas_width = int(self.canvas.cget("width"))
        canvas_height = int(self.canvas.cget("height"))
        pet_size = 108 if self.pet.stage != "egg" else max(32, min(64, canvas_height - 8))
        pet_x = canvas_width // 2
        pet_y = (
            canvas_height // 2
            if self.pet.stage == "egg"
            else min(canvas_height - pet_size // 2 - 4, canvas_height // 2 + PET_VISUAL_Y_OFFSET)
        )
        padding = 8
        pet_box = (
            pet_x - pet_size // 2 - padding,
            pet_y - pet_size // 2 - padding,
            pet_x + pet_size // 2 + padding,
            pet_y + pet_size // 2 + padding,
        )

        overlap_left = max(dust_box[0], pet_box[0])
        overlap_top = max(dust_box[1], pet_box[1])
        overlap_right = min(dust_box[2], pet_box[2])
        overlap_bottom = min(dust_box[3], pet_box[3])
        if overlap_left >= overlap_right or overlap_top >= overlap_bottom:
            return False

        return True

    def _dust_overlaps_existing(self, dust: Dust) -> bool:
        if self.dust_manager is None:
            return False

        dust_box = self._dust_box(dust)
        dust_area = (dust_box[2] - dust_box[0]) * (dust_box[3] - dust_box[1])
        for existing in self.dust_manager.dust_list:
            if existing.id == dust.id:
                continue
            existing_box = self._dust_box(existing)
            overlap_left = max(dust_box[0], existing_box[0])
            overlap_top = max(dust_box[1], existing_box[1])
            overlap_right = min(dust_box[2], existing_box[2])
            overlap_bottom = min(dust_box[3], existing_box[3])
            if overlap_left >= overlap_right or overlap_top >= overlap_bottom:
                continue
            overlap_area = (overlap_right - overlap_left) * (overlap_bottom - overlap_top)
            if overlap_area / dust_area >= 0.2:
                return True
        return False

    def _dust_box(self, dust: Dust) -> tuple[int, int, int, int]:
        half = config.DUST_SIZE // 2
        return (dust.x - half, dust.y - half, dust.x + half, dust.y + half)

    def _redraw_all_dust(self) -> None:
        if self.dust_manager is None:
            return
        for dust in list(self.dust_manager.dust_list):
            self._draw_dust(dust)

    def _draw_full_indicator(self) -> None:
        if self.canvas is None:
            return
        tag = "full-indicator"
        width = int(self.canvas.cget("width"))
        bubble_right = width - 12
        bubble_left = bubble_right - 54
        bubble_top = 8
        bubble_bottom = bubble_top + 44
        self.canvas.create_oval(bubble_left, bubble_top, bubble_right, bubble_bottom, fill="#FFFFFF", outline="", tags=tag)
        self.canvas.create_polygon(
            bubble_left + 8,
            bubble_bottom - 7,
            bubble_left + 20,
            bubble_bottom - 3,
            bubble_left + 8,
            bubble_bottom + 6,
            fill="#FFFFFF",
            outline="",
            tags=tag,
        )
        self.canvas.create_rectangle(bubble_left + 16, bubble_top + 18, bubble_left + 34, bubble_top + 28, fill="#D86B2A", outline=INK, width=1, tags=tag)
        self.canvas.create_rectangle(bubble_left + 31, bubble_top + 13, bubble_left + 46, bubble_top + 22, fill="#F5B45C", outline=INK, width=1, tags=tag)


def _find_mint_screen_bounds(image: Image.Image) -> tuple[int, int, int, int]:
    """Find the largest mint LCD area inside the device image."""
    width, height = image.size
    mask: set[tuple[int, int]] = set()

    for y in range(height):
        for x in range(width):
            r, g, b, _ = image.getpixel((x, y))
            is_mint = (
                115 <= r <= 225
                and 145 <= g <= 235
                and 130 <= b <= 230
                and g >= r + 6
                and abs(g - b) <= 48
            )
            if is_mint:
                mask.add((x, y))

    best: tuple[int, tuple[int, int, int, int]] | None = None
    seen: set[tuple[int, int]] = set()
    for point in list(mask):
        if point in seen:
            continue

        queue = [point]
        seen.add(point)
        xs: list[int] = []
        ys: list[int] = []

        for cx, cy in queue:
            xs.append(cx)
            ys.append(cy)
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                neighbor = (nx, ny)
                if neighbor in mask and neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)

        bounds = (min(xs), min(ys), max(xs), max(ys))
        area = len(xs)
        if best is None or area > best[0]:
            best = (area, bounds)

    if best is None:
        half = SCREEN_SIZE // 2
        return (
            SCREEN_CENTER_X - half,
            SCREEN_CENTER_Y - half,
            SCREEN_CENTER_X + half,
            SCREEN_CENTER_Y + half,
        )

    left, top, right, bottom = best[1]
    return left, top, right, bottom


def _contain_image(image: Image.Image, max_width: int, max_height: int) -> Image.Image:
    """Resize an image to fit inside a box without cropping."""
    image = image.convert("RGBA")
    ratio = min(max_width / image.width, max_height / image.height)
    width = max(1, int(image.width * ratio))
    height = max(1, int(image.height * ratio))
    resized = image.resize((width, height), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (max_width, max_height), (0, 0, 0, 0))
    canvas.alpha_composite(resized, ((max_width - width) // 2, (max_height - height) // 2))
    return canvas


def _visible_center_offset(image: Image.Image) -> tuple[int, int]:
    """Return the offset needed to center visible pixels, ignoring transparent padding."""
    alpha_bbox = image.getchannel("A").getbbox()
    if alpha_bbox is None:
        return (0, 0)
    left, top, right, bottom = alpha_bbox
    visible_center_x = (left + right) / 2
    visible_center_y = (top + bottom) / 2
    return (
        int(round(image.width / 2 - visible_center_x)),
        int(round(image.height / 2 - visible_center_y)),
    )


def _fallback_egg_image(pet_id: int) -> Image.Image:
    colors = {
        1: ("#7DB7FF", "#D8ECFF"),
        2: ("#BFA6FF", "#EFE8FF"),
        3: ("#FF9CCC", "#FFE1EF"),
        4: ("#FF6F73", "#FFD6D8"),
        5: ("#7EDB8A", "#DFF8E4"),
    }
    body, shine = colors.get(pet_id, colors[1])
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))

    pixels = image.load()
    outline = (47, 42, 40, 255)
    body_rgba = _hex_to_rgba(body)
    shine_rgba = _hex_to_rgba(shine)

    cx, cy = 32, 32
    radius = 22
    for y in range(64):
        for x in range(64):
            dx = x - cx
            dy = y - cy
            distance = dx * dx + dy * dy
            if (radius - 2) ** 2 <= distance <= radius**2:
                pixels[x, y] = outline
            elif distance < (radius - 2) ** 2:
                pixels[x, y] = body_rgba

    for x in range(22, 34):
        for y in range(16, 23):
            if (x - 22) + (y - 16) < 12:
                pixels[x, y] = shine_rgba

    return image


def _hex_to_rgba(color: str) -> tuple[int, int, int, int]:
    color = color.lstrip("#")
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16), 255)


def _action_icon(action: str) -> Image.Image:
    image = Image.new("RGBA", (28, 24), (0, 0, 0, 0))
    px = image.load()

    def rect(x1: int, y1: int, x2: int, y2: int, color: str) -> None:
        rgba = _hex_to_rgba(color)
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                if 0 <= x < 28 and 0 <= y < 24:
                    px[x, y] = rgba

    if action in {"feed", "cookie"}:
        rect(3, 11, 15, 17, "#D86B2A" if action == "feed" else "#C58A3A")
        rect(12, 7, 23, 12, "#F5B45C" if action == "feed" else "#E6B35A")
        rect(20, 6, 25, 9, "#FFFFFF")
        return image

    if action == "pet":
        rect(5, 10, 9, 17, "#FFD7B5")
        rect(10, 7, 13, 18, "#FFD7B5")
        rect(14, 8, 17, 18, "#FFD7B5")
        rect(18, 10, 21, 17, "#FFD7B5")
        rect(7, 17, 20, 21, "#FFD7B5")
        rect(6, 9, 21, 21, "#2F2A28")
        rect(7, 10, 20, 20, "#FFD7B5")
        return image

    if action == "hug":
        rect(7, 6, 12, 15, "#FFD7B5")
        rect(16, 6, 21, 15, "#FFD7B5")
        rect(10, 14, 18, 19, "#F25F8C")
        rect(13, 17, 15, 21, "#F25F8C")
        return image

    if action == "affection":
        rect(7, 7, 12, 18, "#FFD7B5")
        rect(16, 7, 21, 18, "#FFD7B5")
        rect(11, 14, 17, 21, "#F25F8C")
        rect(14, 18, 16, 22, "#F25F8C")
        return image

    if action == "play":
        rect(6, 8, 21, 17, "#75C7FF")
        rect(3, 11, 6, 14, "#75C7FF")
        rect(21, 11, 24, 14, "#75C7FF")
        rect(9, 10, 11, 12, "#2F2A28")
        rect(16, 13, 18, 15, "#2F2A28")
        return image

    if action == "clean":
        rect(7, 7, 20, 11, "#8ED1FF")
        rect(10, 12, 17, 20, "#8ED1FF")
        rect(4, 17, 23, 20, "#B7ECFF")
        return image

    if action == "restart":
        rect(8, 6, 19, 9, "#7EDB8A")
        rect(17, 4, 22, 11, "#7EDB8A")
        rect(8, 15, 19, 18, "#7EDB8A")
        rect(6, 13, 11, 20, "#7EDB8A")
        return image

    rect(8, 8, 19, 19, "#FFD0E8")
    return image


def _apply_dirt_overlay(image: Image.Image, dust_count: int) -> Image.Image:
    if dust_count <= 0:
        return image

    dirty = image.copy().convert("RGBA")
    pixels = dirty.load()
    width, height = dirty.size
    specks = min(18, dust_count * 3)
    speck_strength = min(0.7, (45 + dust_count * 18) / 255)
    shade_strength = min(0.28, dust_count * 0.03) if dust_count >= 5 else 0.0
    dust_rgb = (116, 93, 72)
    shade_rgb = (92, 70, 50)

    for index in range(specks):
        x = (index * 17 + dust_count * 11) % max(1, width - 8) + 4
        y = (index * 23 + dust_count * 7) % max(1, height - 8) + 4
        radius = 1 + (index + dust_count) % 3
        for py in range(y - radius, y + radius + 1):
            for px in range(x - radius, x + radius + 1):
                if 0 <= px < width and 0 <= py < height and pixels[px, py][3] > 0:
                    pixels[px, py] = _blend_pixel(pixels[px, py], dust_rgb, speck_strength)

    if shade_strength:
        for py in range(height):
            for px in range(width):
                if pixels[px, py][3] > 0:
                    pixels[px, py] = _blend_pixel(pixels[px, py], shade_rgb, shade_strength)
    return dirty


def _blend_pixel(pixel: tuple[int, int, int, int], color: tuple[int, int, int], strength: float) -> tuple[int, int, int, int]:
    r, g, b, a = pixel
    return (
        int(r * (1 - strength) + color[0] * strength),
        int(g * (1 - strength) + color[1] * strength),
        int(b * (1 - strength) + color[2] * strength),
        a,
    )
