from controller.types import ActionType, AppState, CommandType, MenuAction, MenuId, UserCommand
import model.dino_game as dino_game_module
from model.enums import GameEvent
from model.observer import Observer
from model.shop import Shop

MAIN_MENU = [
    MenuAction(ActionType.SHOP),
    MenuAction(ActionType.PLAY),
    MenuAction(ActionType.SLEEP),
    MenuAction(ActionType.EXIT),
]
DEATH_MENU = [
    MenuAction(ActionType.RESURRECT),
    MenuAction(ActionType.EXIT),
]
SLEEP_MENU = [
    MenuAction(ActionType.WAKE),
    MenuAction(ActionType.EXIT),
]


class GameController(Observer):

    def __init__(self, model, view, shop=None, ask_name_on_start=False):
        self.model = model
        self.view = view
        self.shop = shop or Shop(model)
        self.ask_name_on_start = ask_name_on_start

        self._menus: dict[MenuId, list[MenuAction]] = {
            MenuId.MAIN: list(MAIN_MENU),
            MenuId.SHOP: (
                [MenuAction(ActionType.BUY_ITEM, item_id) for item_id in self.shop.items]
                + [MenuAction(ActionType.SKINS), MenuAction(ActionType.BACK)]
            ),
            MenuId.SKINS: (
                [MenuAction(ActionType.SELECT_SKIN, skin_id) for skin_id in self.shop.skin_prices]
                + [MenuAction(ActionType.BACK)]
            ),
            MenuId.DEATH: list(DEATH_MENU),
            MenuId.SLEEP: list(SLEEP_MENU),
        }

        if not model.is_alive:
            self.menu_id = MenuId.DEATH
        elif model.is_sleeping:
            self.menu_id = MenuId.SLEEP
        else:
            self.menu_id = MenuId.MAIN

        self.selected_idx = 0
        self.state = AppState.MENU
        self.running = False
        self._closed = False
        self.active_minigame = None

        self.model.add_observer(self)

    @property
    def menu(self) -> list[MenuAction]:
        return self._menus[self.menu_id]

    def update(self, event_name, data=None):
        if event_name == GameEvent.PET_DIED:
            self._open_menu(MenuId.DEATH)
        elif event_name == GameEvent.PET_RESURRECTED:
            self._open_menu(MenuId.MAIN)
        elif event_name == GameEvent.ACTION_SLEEP:
            self._open_menu(MenuId.SLEEP)
        elif event_name == GameEvent.ACTION_WAKE_UP and self.model.is_alive:
            self._open_menu(MenuId.MAIN)

    def run(self):
        self.view.start_loop(
            on_start=self._on_start,
            on_tick=self._on_tick,
            on_command=self.handle_command,
            on_close=self._on_close,
        )

    def _on_start(self):
        self.running = True
        self._closed = False
        self._show_menu()
        if self.ask_name_on_start:
            self._prompt_pet_name(is_resurrection=False)

    def _on_tick(self, dt: float):
        if not self.running or dt <= 0:
            return
        self.model.pass_time(dt)
        if self.state == AppState.MINIGAME and self.active_minigame is not None:
            if not self.model.is_alive:
                self._finish_minigame(aborted=True)
                return
            self.active_minigame.update(dt)
            if self.active_minigame is not None and self.active_minigame.is_game_over:
                self._finish_minigame(aborted=False)

    def handle_command(self, command: UserCommand):
        if not self.running or not isinstance(command, UserCommand):
            return

        if command.kind == CommandType.EXIT:
            self.request_exit()
            return

        if self.state == AppState.MINIGAME:
            if command.kind == CommandType.JUMP and self.active_minigame is not None:
                self.active_minigame.jump()
            elif command.kind in (CommandType.QUIT_MINIGAME, CommandType.BACK):
                self._finish_minigame(aborted=True)
            return

        if command.kind == CommandType.NEXT:
            self._move(1)
        elif command.kind == CommandType.PREV:
            self._move(-1)
        elif command.kind == CommandType.CONFIRM:
            self._execute(self.menu[self.selected_idx])
        elif command.kind == CommandType.BACK:
            self._go_back()
        elif command.kind == CommandType.HOVER:
            self._hover_item(command.payload)
        elif command.kind == CommandType.SELECT:
            self._select_item(command.payload)
        elif command.kind == CommandType.EXECUTE:
            self._execute_action(command.payload)

    def _hover_item(self, idx):
        if isinstance(idx, int) and 0 <= idx < len(self.menu) and idx != self.selected_idx:
            self.selected_idx = idx
            self._show_menu()

    def _select_item(self, idx):
        if isinstance(idx, int) and 0 <= idx < len(self.menu):
            self.selected_idx = idx
            self._show_menu()
            self._execute(self.menu[self.selected_idx])

    def _execute_action(self, action):
        if isinstance(action, MenuAction):
            if action.kind == ActionType.EXIT:
                self.request_exit()
                return
            if action in self.menu:
                self._select_item(self.menu.index(action))

    def request_exit(self):
        if self.state == AppState.MINIGAME and self.active_minigame is not None:
            self._finish_minigame(aborted=True)
        self.running = False
        self.view.stop_loop()

    def _on_close(self):
        if self._closed:
            return
        self._closed = True
        if self.state == AppState.MINIGAME and self.active_minigame is not None:
            self._finish_minigame(aborted=True)
        self.running = False
        self.model.save_state()

    def _execute(self, action: MenuAction):
        if action.kind == ActionType.EXIT:
            self.request_exit()
            return

        if action.kind == ActionType.RESURRECT:
            self.model.resurrect()
            self._prompt_pet_name(is_resurrection=True)
            return

        if not self.model.is_alive:
            return

        if action.kind == ActionType.SHOP:
            self._open_menu(MenuId.SHOP)
        elif action.kind == ActionType.BACK:
            self._go_back()
        elif action.kind == ActionType.SKINS:
            self._open_menu(MenuId.SKINS)
        elif action.kind == ActionType.SELECT_SKIN and action.target is not None:
            if self.model.owns_skin(action.target):
                self.model.equip_skin(action.target)
            else:
                self.shop.buy_skin(action.target)
        elif action.kind == ActionType.PLAY:
            if self.model.start_play():
                self._start_minigame()
        elif action.kind == ActionType.SLEEP:
            self.model.start_sleep()
        elif action.kind == ActionType.WAKE:
            self.model.wake_up()
        elif action.kind == ActionType.BUY_ITEM and action.target is not None:
            self.shop.buy(action.target)

    def _start_minigame(self):
        game = dino_game_module.DinoGame(high_score=self.model.high_score)
        self.active_minigame = game
        self.state = AppState.MINIGAME
        self.view.open_minigame(game)

    def _finish_minigame(self, aborted: bool):
        game = self.active_minigame
        if game is None:
            return
        self.active_minigame = None
        self.state = AppState.MENU

        self.model.record_minigame_result(game.score)

        if not aborted and game.is_game_over and self.model.is_alive:
            self.view.show_minigame_game_over(game)

        self.view.close_minigame()
        self._show_menu()

    def _prompt_pet_name(self, is_resurrection=False):
        new_name = self.view.ask_pet_name(self.model.name, is_resurrection=is_resurrection)
        if new_name and new_name.strip():
            self.model.rename(new_name)

    def _go_back(self):
        if self.menu_id == MenuId.SKINS:
            self._open_menu(MenuId.SHOP)
        elif self.menu_id == MenuId.SHOP:
            self._open_menu(MenuId.MAIN)

    def _move(self, direction):
        self.selected_idx = (self.selected_idx + direction) % len(self.menu)
        self._show_menu()

    def _open_menu(self, menu_id: MenuId):
        self.menu_id = menu_id
        self.selected_idx = 0
        self._show_menu()

    def _show_menu(self):
        self.view.show_menu(self.menu_id, self.menu, self.selected_idx)
