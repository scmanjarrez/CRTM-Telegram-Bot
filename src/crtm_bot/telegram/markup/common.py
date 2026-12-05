"""Define shared building blocks for Telegram inline keyboards.

Provides the button model, the row chunking rule and the helpers that
convert buttons into an InlineKeyboardMarkup. Used by every markup module.
"""

from collections.abc import Generator, Sequence
from dataclasses import dataclass
from typing import Final

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from crtm_bot.telegram import callback_data as cb

KB_MAX_WIDTH: Final[int] = 4
"""Maximum number of buttons allowed in a single keyboard row."""


@dataclass(slots=True, frozen=True)
class Button:
    """Inline keyboard button with an already encoded callback.

    Attributes:
        text: Label shown on the button.
        callback_data: Encoded callback string sent back to the bot.
    """

    text: str
    callback_data: str


def chunk[T](elements: Sequence[T]) -> Generator[Sequence[T], None, None]:
    """Split a sequence into consecutive rows of at most KB_MAX_WIDTH.

    Args:
        elements: Items to split into rows.

    Yields:
        Consecutive slices of at most KB_MAX_WIDTH items each.
    """
    for idx in range(0, len(elements), KB_MAX_WIDTH):
        yield elements[idx : idx + KB_MAX_WIDTH]


def make_button(text: str, data: cb.CallbackData) -> Button:
    """Build a button whose callback is a structured CallbackData.

    Args:
        text: Label shown on the button.
        data: Structured callback carried by the button.

    Returns:
        The button with its encoded callback string.
    """
    return Button(text=text, callback_data=data.encode())


def back_menu_button() -> Button:
    """Build the button that returns to the main menu.

    Returns:
        The '« Menú' button.
    """
    return make_button("« Menú", cb.main())


def update_button(data: cb.CallbackData) -> Button:
    """Build the button that refreshes the current view.

    Args:
        data: Callback that re-renders the current view.

    Returns:
        The 'Actualizar' button.
    """
    return make_button("🔃 Actualizar 🔃", data)


def build_markup(rows: Sequence[Sequence[Button]]) -> InlineKeyboardMarkup:
    """Convert rows of buttons into a Telegram inline keyboard.

    Args:
        rows: Button rows, top to bottom.

    Returns:
        The inline keyboard markup with the same layout.
    """
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=bt.text, callback_data=bt.callback_data
                )
                for bt in row
            ]
            for row in rows
        ]
    )
