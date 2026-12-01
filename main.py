import argparse
import curses
import tkinter as tk

from controller.game_controller import GameController
from model.pet import Pet
from model.shop import Shop
from view.console_view import ConsoleView
from view.gui_view import GuiView


def run_app(view_factory):
    pet = Pet("Reksio")
    is_new_game = not pet.load_state()
    shop = Shop(pet)
    view = view_factory(pet, shop)
    controller = GameController(pet, view, shop, ask_name_on_start=is_new_game)
    controller.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tamagotchi (GUI lub tryb tekstowy)")
    parser.add_argument(
        "--console",
        action="store_true",
        help="Uruchom klasyczną wersję tekstową w terminalu (curses)",
    )
    args = parser.parse_args()
    try:
        if args.console:
            curses.wrapper(lambda stdscr: run_app(lambda pet, shop: ConsoleView(stdscr, pet, shop)))
        else:
            run_app(lambda pet, shop: GuiView(tk.Tk(), pet, shop))
    except KeyboardInterrupt:
        pass
