import curses
from enum import Enum
import sys

from controller.types import CommandType, UserCommand

MENU_KEYS = {
    curses.KEY_RIGHT: UserCommand(CommandType.NEXT),
    curses.KEY_LEFT: UserCommand(CommandType.PREV),
    curses.KEY_ENTER: UserCommand(CommandType.CONFIRM),
    10: UserCommand(CommandType.CONFIRM),
    13: UserCommand(CommandType.CONFIRM),
    27: UserCommand(CommandType.BACK),
    curses.KEY_BACKSPACE: UserCommand(CommandType.BACK),
    8: UserCommand(CommandType.BACK),
    127: UserCommand(CommandType.BACK),
}

MINIGAME_KEYS = {
    **{
        k: UserCommand(CommandType.JUMP)
        for k in (ord(" "), curses.KEY_UP, ord("w"), ord("W"), 10, 13, curses.KEY_ENTER)
    },
    **{k: UserCommand(CommandType.QUIT_MINIGAME) for k in (27, ord("q"), ord("Q"))},
}


class TextKey(Enum):
    CONFIRM = "confirm"
    CANCEL = "cancel"
    BACKSPACE = "backspace"


RESIZE = "RESIZE"


def read_key(stdscr):
    key = stdscr.getch()
    if key == getattr(curses, "KEY_RESIZE", None):
        if sys.platform == "win32":
            try:
                curses.resize_term(0, 0)
            except curses.error:
                pass
        return RESIZE
    return key


def read_text_key(stdscr):
    try:
        key = stdscr.get_wch() if hasattr(stdscr, "get_wch") else stdscr.getch()
    except curses.error:
        return None

    if key == getattr(curses, "KEY_RESIZE", None):
        if sys.platform == "win32":
            try:
                curses.resize_term(0, 0)
            except curses.error:
                pass
        return RESIZE

    if key in (curses.KEY_ENTER, 10, 13, "\n", "\r"):
        return TextKey.CONFIRM
    if key in (27, "\x1b"):
        return TextKey.CANCEL
    if key in (curses.KEY_BACKSPACE, 8, 127, "\x08", "\x7f", "\b"):
        return TextKey.BACKSPACE
    if key in (3, "\x03"):
        raise KeyboardInterrupt

    if isinstance(key, int):
        return chr(key) if 32 <= key < 127 else None
    if isinstance(key, str) and len(key) == 1 and key.isprintable() and key not in ("\n", "\r", "\t"):
        return key
    return None
