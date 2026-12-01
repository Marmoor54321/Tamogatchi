import curses
import time

from model.enums import GameEvent
from model.shop import Shop
from view.base import GameView
from view.common import MENU_FIELDS, PET_FIELDS, STATS_FIELDS, message_for
from view.console import messages
from view.console.canvas import Canvas
from view.console.keys import MENU_KEYS, MINIGAME_KEYS, RESIZE, read_key
from view.console.layout import HINT, ROW_HINT, SCREEN_H, SCREEN_W, TOO_SMALL
from view.console.menu_panel import MenuPanel
from view.console.message_panel import MessagePanel
from view.console.minigame_screen import MinigameScreen
from view.console.name_dialog import NameDialog
from view.console.pet_panel import PetPanel
from view.console.stats_panel import StatsPanel

MINIGAME_FPS = 30


class ConsoleView(GameView):
    def __init__(self, stdscr, pet, shop=None, tick_ms=500):
        self.stdscr = stdscr
        self.pet = pet
        self.shop = shop or Shop(pet)
        self.tick_ms = tick_ms
        self.in_minigame = False
        self._running = False
        self._modal_ran = False
        self._active_game = None
        self._next_frame = time.monotonic()
        self.pet.add_observer(self)

        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.stdscr.timeout(tick_ms)
        if hasattr(curses, "set_escdelay"):
            try:
                curses.set_escdelay(25)
            except curses.error:
                pass

        self.canvas = Canvas(stdscr)
        self.stats = StatsPanel(self.canvas, pet)
        self.pet_panel = PetPanel(self.canvas, pet)
        self.message = MessagePanel(self.canvas)
        self.menu = MenuPanel(self.canvas, pet, self.shop)
        self.panels = [self.stats, self.pet_panel, self.message, self.menu]
        self.minigame = MinigameScreen(self.canvas, pet)
        self.name_dialog = NameDialog(self.canvas)

        self.message.set(*(messages.WELCOME if pet.is_alive else messages.DIED_WHILE_AWAY))
        self.full_redraw()

    def start_loop(self, on_start, on_tick, on_command, on_close):
        self._running = True
        self._modal_ran = False
        try:
            on_start()
            last_tick = time.monotonic()
            self._modal_ran = False

            while self._running:
                if self.in_minigame:
                    cmd = self._poll_minigame_command()
                else:
                    cmd = self._poll_menu_command()

                now = time.monotonic()
                dt = now - last_tick
                last_tick = now

                if cmd is not None:
                    on_command(cmd)
                    if self._modal_ran:
                        last_tick = time.monotonic()
                        self._modal_ran = False
                        continue

                if self._running and dt > 0:
                    on_tick(dt)
                    if self._modal_ran:
                        last_tick = time.monotonic()
                        self._modal_ran = False
        finally:
            self._running = False
            if self._active_game is not None:
                self._active_game.remove_observer(self)
                self._active_game = None
            on_close()

    def stop_loop(self):
        self._running = False

    def _poll_menu_command(self):
        wait = self.pet_panel.next_animation_change(time.monotonic())
        timeout = self.tick_ms if wait is None else min(self.tick_ms, max(10, int(wait * 1000) + 1))
        self.stdscr.timeout(timeout)
        key = read_key(self.stdscr)
        self._animate()
        if key == RESIZE:
            self.full_redraw()
            return None
        return MENU_KEYS.get(key)

    def _poll_minigame_command(self):
        frame = 1 / MINIGAME_FPS
        now = time.monotonic()
        self._next_frame = max(self._next_frame + frame, now)
        self.stdscr.timeout(max(0, int((self._next_frame - now) * 1000)))
        key = read_key(self.stdscr)
        rest = self._next_frame - time.monotonic()
        if rest > 0:
            curses.napms(int(rest * 1000))
        curses.flushinp()
        return None if key == RESIZE else MINIGAME_KEYS.get(key)

    def _animate(self):
        if self.in_minigame or self.canvas.too_small:
            return
        if self.pet_panel.update_animation(time.monotonic()):
            self.pet_panel.redraw()

    def show_menu(self, menu_id, items, selected_idx):
        menu_changed = menu_id != self.menu.menu_id
        self.menu.set_items(menu_id, items, selected_idx)
        self.pet_panel.preview_skin = self.menu.hovered_skin()
        self.message.show_hint(self.menu.describe_hovered())
        if self.in_minigame:
            return
        if menu_changed and not self.canvas.too_small:
            self.menu.draw_frame()
        self.menu.redraw()
        self.pet_panel.redraw()
        self.message.redraw()

    def ask_pet_name(self, current_name, is_resurrection=False):
        self._modal_ran = True
        self.full_redraw()
        self.stdscr.timeout(-1)
        try:
            return self.name_dialog.run(
                self.stdscr,
                current_name,
                is_resurrection=is_resurrection,
                redraw_bg=self.full_redraw,
            )
        finally:
            self.stdscr.timeout(self.tick_ms)
            self.full_redraw()

    def update(self, event_name, data=None):
        if event_name == GameEvent.MINIGAME_UPDATED:
            if self.in_minigame and data is not None:
                self.minigame.draw(data)
            return
        if event_name == GameEvent.MINIGAME_GAME_OVER:
            return

        msg = message_for(event_name, data, shop=self.shop)
        if msg:
            self.message.set(*msg)

        if self.in_minigame:
            return

        if event_name == GameEvent.STATS_CHANGED:
            changed = data.get("rounded") if isinstance(data, dict) else None
            if changed is not None and not changed:
                return
            panels = []
            if changed is None or changed & STATS_FIELDS:
                panels.append(self.stats)
            if changed is None or changed & PET_FIELDS:
                panels.append(self.pet_panel)
            if changed is None or changed & MENU_FIELDS:
                panels.append(self.menu)
            if panels:
                self._redraw(*panels)
            if self.message.hint and (changed is None or changed & MENU_FIELDS):
                self.message.show_hint(self.menu.describe_hovered())
                self.message.redraw()
        elif event_name == GameEvent.PET_DIED:
            self.full_redraw()
        elif event_name == GameEvent.PET_RESURRECTED:
            self._redraw(self.message, self.pet_panel)
        elif event_name == GameEvent.PET_RENAMED:
            if not self.canvas.too_small:
                self.pet_panel.draw_frame()
            self._redraw(self.pet_panel, self.message)
        elif isinstance(event_name, GameEvent) and event_name.value.startswith("action_"):
            self._redraw(self.stats, self.message, self.pet_panel, self.menu)

    @staticmethod
    def _redraw(*panels):
        for panel in panels:
            panel.redraw()

    def full_redraw(self):
        c = self.canvas
        c.erase()
        c.too_small = not c.fits(SCREEN_H, SCREEN_W)
        if c.too_small:
            c.put(0, 0, TOO_SMALL, c.style["bad"])
            c.refresh()
            return

        for panel in self.panels:
            panel.draw_frame()
        c.put(ROW_HINT, 2, HINT, c.style["hint"])
        self._redraw(*self.panels)

    def open_minigame(self, game):
        self.in_minigame = True
        self._active_game = game
        game.add_observer(self)
        self._next_frame = time.monotonic()
        self.canvas.erase()
        self.minigame.draw(game)

    def show_minigame_game_over(self, game):
        self._modal_ran = True
        self.minigame.draw_game_over(game)
        curses.napms(350)
        curses.flushinp()
        self.stdscr.timeout(-1)
        self.stdscr.getch()

    def close_minigame(self):
        if self._active_game is not None:
            self._active_game.remove_observer(self)
            self._active_game = None
        self.in_minigame = False
        self.stdscr.timeout(self.tick_ms)
        self.full_redraw()
