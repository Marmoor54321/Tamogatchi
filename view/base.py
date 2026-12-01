from abc import ABC, abstractmethod
from collections.abc import Callable

from controller.types import MenuAction, MenuId, UserCommand
from model.dino_game import DinoGame
from model.observer import Observer


class GameView(Observer, ABC):

    @abstractmethod
    def start_loop(
        self,
        on_start: Callable[[], None],
        on_tick: Callable[[float], None],
        on_command: Callable[[UserCommand], None],
        on_close: Callable[[], None],
    ) -> None:
        pass

    @abstractmethod
    def stop_loop(self) -> None:
        pass

    @abstractmethod
    def show_menu(
        self,
        menu_id: MenuId,
        items: list[MenuAction],
        selected_idx: int,
    ) -> None:
        pass

    @abstractmethod
    def ask_pet_name(self, current_name: str, is_resurrection: bool = False) -> str | None:
        pass

    @abstractmethod
    def open_minigame(self, game: DinoGame) -> None:
        pass

    @abstractmethod
    def show_minigame_game_over(self, game: DinoGame) -> None:
        pass

    @abstractmethod
    def close_minigame(self) -> None:
        pass
