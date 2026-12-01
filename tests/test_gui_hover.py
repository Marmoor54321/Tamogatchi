import tkinter as tk
import unittest

from controller.types import ActionType, MenuAction, MenuId
from model.enums import SkinId
from model.pet import Pet
from model.shop import Shop
from view.common import MessageStyle
from view.gui.menu_panel import MenuPanel
from view.gui.message_panel import MessagePanel


class GuiHoverStabilityTests(unittest.TestCase):

    def _create_root(self):
        try:
            root = tk.Tk()
            root.withdraw()
            return root
        except tk.TclError as exc:
            self.skipTest(f"Tkinter display unavailable: {exc}")

    def test_menu_panel_no_layout_jump_on_hover(self):
        root = self._create_root()
        try:
            pet = Pet("Reksio")
            pet.money = 500
            shop = Shop(pet)
            panel = MenuPanel(root, pet, shop, on_hover=lambda _i: None, on_select=lambda _i: None)
            panel.pack(fill="x")

            menus = [
                (
                    MenuId.MAIN,
                    [
                        MenuAction(ActionType.SHOP),
                        MenuAction(ActionType.PLAY),
                        MenuAction(ActionType.SLEEP),
                        MenuAction(ActionType.EXIT),
                    ],
                ),
                (
                    MenuId.SHOP,
                    [MenuAction(ActionType.BUY_ITEM, item_id) for item_id in shop.items]
                    + [MenuAction(ActionType.SKINS), MenuAction(ActionType.BACK)],
                ),
                (
                    MenuId.SKINS,
                    [MenuAction(ActionType.SELECT_SKIN, skin_id) for skin_id in SkinId]
                    + [MenuAction(ActionType.BACK)],
                ),
            ]

            for menu_id, items in menus:
                panel.set_items(menu_id, items, 0)
                panel.redraw(force=True)
                root.update_idletasks()

                baseline = [
                    (btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height())
                    for btn in panel._buttons
                ]

                for hover_idx in range(len(items)):
                    panel.set_items(menu_id, items, hover_idx)
                    panel.redraw()
                    root.update_idletasks()

                    for btn in panel._buttons:
                        self.assertEqual(int(btn.cget("highlightthickness")), MenuPanel.BUTTON_BORDER)

                    current = [
                        (btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height())
                        for btn in panel._buttons
                    ]
                    self.assertEqual(
                        current,
                        baseline,
                        f"Layout shifted in {menu_id} when hovering index {hover_idx}",
                    )
        finally:
            root.destroy()

    def test_message_panel_no_height_jump_between_message_and_hint(self):
        root = self._create_root()
        try:
            panel = MessagePanel(root)
            panel.pack(fill="x")

            panel.set("Zwierzak zasnal. Zzz... (+1 energii co 2 s)", MessageStyle.SLEEPY)
            panel.redraw(force=True)
            root.update_idletasks()
            base_height = panel.winfo_height()

            panel.show_hint(("Jablko (10$): Glod +20, Energia +5", MessageStyle.INFO))
            panel.redraw()
            root.update_idletasks()
            self.assertEqual(panel.winfo_height(), base_height)

            panel.show_hint(None)
            panel.set("Mniam! (+Glod)", MessageStyle.GOOD)
            panel.redraw()
            root.update_idletasks()
            self.assertEqual(panel.winfo_height(), base_height)
        finally:
            root.destroy()
