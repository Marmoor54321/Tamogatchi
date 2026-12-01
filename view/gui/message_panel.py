import tkinter as tk

from view.common import MessageStyle, UiText
from view.gui import theme

STYLE_ICONS = {
    MessageStyle.GOOD: "✔",
    MessageStyle.INFO: "ℹ",
    MessageStyle.WARN: "⚠",
    MessageStyle.BAD: "✖",
    MessageStyle.SLEEPY: "💤",
    MessageStyle.TEXT: "•",
}


class MessagePanel(tk.Frame):

    PANEL_HEIGHT = 64

    def __init__(self, parent):
        super().__init__(
            parent,
            bg=theme.BG_PANEL,
            highlightbackground=theme.BORDER_SUBTLE,
            highlightthickness=1,
            padx=14,
            pady=10,
            height=self.PANEL_HEIGHT,
        )
        self.pack_propagate(False)

        self.text = ""
        self.style_name = MessageStyle.INFO
        self.hint = None
        self._rendered = None

        self.accent_bar = tk.Frame(self, width=5, bg=theme.STYLE_COLORS[MessageStyle.INFO])
        self.accent_bar.pack(side="left", fill="y", padx=(0, 12))

        content = tk.Frame(self, bg=theme.BG_PANEL)
        content.pack(side="left", fill="both", expand=True)

        self.title_label = tk.Label(
            content,
            text=UiText.MESSAGE.value,
            font=theme.FONT_SMALL,
            bg=theme.BG_PANEL,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        self.title_label.pack(fill="x")

        self.msg_label = tk.Label(
            content,
            text="",
            font=theme.FONT_BODY_BOLD,
            bg=theme.BG_PANEL,
            fg=theme.STYLE_COLORS[MessageStyle.INFO],
            anchor="w",
            justify="left",
        )
        self.msg_label.pack(fill="x", pady=(2, 0))

    def set(self, text: str, style_name: MessageStyle | str):
        self.text = text
        self.style_name = style_name
        self.hint = None

    def show_hint(self, hint):
        self.hint = hint

    def redraw(self, force=False):
        if self.hint:
            raw_text, style_name = self.hint
            header = UiText.HINT.value
            prefix = "?"
        else:
            raw_text, style_name = self.text, self.style_name
            header = UiText.MESSAGE.value
            prefix = STYLE_ICONS.get(style_name, "•")

        state = (header, prefix, raw_text, style_name)
        if not force and state == self._rendered:
            return
        self._rendered = state

        color = theme.STYLE_COLORS.get(style_name, theme.TEXT_PRIMARY)
        self.accent_bar.configure(bg=color)
        self.title_label.configure(text=header)
        self.msg_label.configure(text=f"{prefix}  {raw_text}", fg=color)
