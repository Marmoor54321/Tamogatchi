import ast
import inspect
import os
import tempfile
import unittest
from pathlib import Path

from controller.game_controller import GameController
from controller.types import ActionType, AppState, CommandType, MenuAction, MenuId, UserCommand
from model.enums import GameEvent, ItemId, SkinId
from model.pet import Pet
from model.shop import Shop
from view.base import GameView

ROOT_DIR = Path(__file__).resolve().parent.parent


class FakeView(GameView):
    def __init__(self, pet, scenario):
        self.pet = pet
        self.scenario = scenario
        self.events = []
        self.menu_updates = []
        self.minigame_opened = False
        self.minigame_closed = False
        self.game_over_shown = False
        self.stopped = False
        self.closed = False
        self.name_prompts = []

    def update(self, event_name, data=None):
        self.events.append((event_name, data))

    def start_loop(self, on_start, on_tick, on_command, on_close):
        try:
            on_start()
            self.scenario(self, on_tick, on_command)
        finally:
            self.closed = True
            on_close()

    def stop_loop(self):
        self.stopped = True

    def show_menu(self, menu_id, items, selected_idx):
        self.menu_updates.append((menu_id, list(items), selected_idx))

    def ask_pet_name(self, current_name, is_resurrection=False):
        self.name_prompts.append((current_name, is_resurrection))
        return "Burek" if is_resurrection else "Pimpek"

    def open_minigame(self, game):
        self.minigame_opened = True
        game.add_observer(self)

    def show_minigame_game_over(self, game):
        self.game_over_shown = True

    def close_minigame(self):
        self.minigame_closed = True


class ArchitectureTests(unittest.TestCase):

    def test_core_has_no_ui_imports(self):
        forbidden = {"tkinter", "curses", "view.gui", "view.console", "view"}
        for subdir in ("model", "controller"):
            for path in (ROOT_DIR / subdir).rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            top = alias.name.split(".")[0]
                            self.assertNotIn(alias.name, forbidden, f"{path} imports {alias.name}")
                            self.assertNotIn(top, {"tkinter", "curses", "view"}, f"{path} imports {top}")
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        top = node.module.split(".")[0]
                        self.assertNotIn(node.module, forbidden, f"{path} imports from {node.module}")
                        self.assertNotIn(top, {"tkinter", "curses", "view"}, f"{path} imports from {top}")

    def test_game_view_is_abstract(self):
        with self.assertRaises(TypeError):
            GameView()

    def test_controller_has_no_view_mode_flags(self):
        sig = inspect.signature(GameController.__init__)
        self.assertNotIn("event_driven", sig.parameters)
        self.assertNotIn("track_width", sig.parameters)
        self.assertFalse(hasattr(GameController, "step"))
        self.assertFalse(hasattr(GameController, "start_minigame_session"))

    def test_controller_full_flow_with_fake_view(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pet = Pet("Reksio")
            pet.save_file = os.path.join(tmpdir, "save.json")
            pet.money = 200
            shop = Shop(pet)

            def scenario(view, on_tick, on_command):
                # Renamed on start
                self.assertEqual(pet.name, "Pimpek")
                self.assertEqual(controller.menu_id, MenuId.MAIN)

                # Navigate into Shop and buy apple
                on_command(UserCommand(CommandType.CONFIRM))
                self.assertEqual(controller.menu_id, MenuId.SHOP)
                on_command(UserCommand(CommandType.CONFIRM))
                self.assertEqual(pet.money, 190)

                # Open Skins menu, buy & equip kotek
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.SKINS)))
                self.assertEqual(controller.menu_id, MenuId.SKINS)
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.SELECT_SKIN, SkinId.KOTEK)))
                self.assertEqual(pet.active_skin, SkinId.KOTEK)
                self.assertEqual(pet.money, 90)

                # Go back twice to main menu
                on_command(UserCommand(CommandType.BACK))
                self.assertEqual(controller.menu_id, MenuId.SHOP)
                on_command(UserCommand(CommandType.BACK))
                self.assertEqual(controller.menu_id, MenuId.MAIN)

                # Start minigame, jump, then abort
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.PLAY)))
                self.assertEqual(controller.state, AppState.MINIGAME)
                self.assertTrue(view.minigame_opened)
                on_command(UserCommand(CommandType.JUMP))
                on_tick(0.05)
                on_command(UserCommand(CommandType.QUIT_MINIGAME))
                self.assertEqual(controller.state, AppState.MENU)
                self.assertTrue(view.minigame_closed)

                # Sleep and wake
                pet.energy = 50
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.SLEEP)))
                self.assertEqual(controller.menu_id, MenuId.SLEEP)
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.WAKE)))
                self.assertEqual(controller.menu_id, MenuId.MAIN)

                # Death and resurrection
                pet.apply_effects({ "health": -100 })
                self.assertFalse(pet.is_alive)
                self.assertEqual(controller.menu_id, MenuId.DEATH)
                on_command(UserCommand(CommandType.EXECUTE, MenuAction(ActionType.RESURRECT)))
                self.assertTrue(pet.is_alive)
                self.assertEqual(pet.name, "Burek")
                self.assertEqual(controller.menu_id, MenuId.MAIN)

                # Exit
                on_command(UserCommand(CommandType.EXIT))
                self.assertTrue(view.stopped)
                self.assertFalse(controller.running)

            view = FakeView(pet, scenario)
            controller = GameController(pet, view, shop, ask_name_on_start=True)
            controller.run()

            self.assertTrue(view.closed)
            self.assertTrue(os.path.exists(pet.save_file))
            self.assertTrue(any(ev == GameEvent.MINIGAME_UPDATED for ev, _ in view.events))
