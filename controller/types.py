from dataclasses import dataclass
from enum import Enum

from model.enums import ItemId, SkinId


class AppState(Enum):
    MENU = "menu"
    MINIGAME = "minigame"


class MenuId(Enum):
    MAIN = "main"
    SHOP = "shop"
    SKINS = "skins"
    SLEEP = "sleep"
    DEATH = "death"


class ActionType(Enum):
    SHOP = "shop"
    PLAY = "play"
    SLEEP = "sleep"
    WAKE = "wake"
    EXIT = "exit"
    BACK = "back"
    RESURRECT = "resurrect"
    SKINS = "skins"
    BUY_ITEM = "buy_item"
    SELECT_SKIN = "select_skin"


@dataclass(frozen=True)
class MenuAction:
    kind: ActionType
    target: ItemId | SkinId | None = None


class CommandType(Enum):
    NEXT = "next"
    PREV = "prev"
    CONFIRM = "confirm"
    BACK = "back"
    EXIT = "exit"
    HOVER = "hover"
    SELECT = "select"
    EXECUTE = "execute"
    JUMP = "jump"
    QUIT_MINIGAME = "quit_minigame"


@dataclass(frozen=True)
class UserCommand:
    kind: CommandType
    payload: int | MenuAction | None = None
