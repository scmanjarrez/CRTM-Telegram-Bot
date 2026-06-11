from collections.abc import Generator, Sequence
from dataclasses import dataclass

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update

from crtm_bot import database
from crtm_bot.telegram import utils as tg_utils

KB_MAX_WIDTH = 4


@dataclass
class Button:
    text: str
    callback_data: str


def chunk[T](elements: Sequence[T]) -> Generator[Sequence[T], None, None]:
    for idx in range(0, len(elements), KB_MAX_WIDTH):
        yield elements[idx : idx + KB_MAX_WIDTH]


def button(buttons: list[Button]) -> list[InlineKeyboardButton]:
    return [
        InlineKeyboardButton(text=bt.text, callback_data=bt.callback_data)
        for bt in buttons
    ]


def button_url(buttons: list[Button]) -> list[InlineKeyboardButton]:
    return [
        InlineKeyboardButton(text=bt.text, url=bt.callback_data)
        for bt in buttons
    ]


def markup(buttons: list[Button]) -> InlineKeyboardMarkup | None:
    if buttons:
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        text=bt.text, callback_data=bt.callback_data
                    )
                ]
                for bt in buttons
            ]
        )

    return None


def add_upd_button(
    keyboard: list[list[InlineKeyboardButton]], callback_data: str
) -> None:
    keyboard.append(
        button([Button(text="🔃 Actualizar 🔃", callback_data=callback_data)])
    )


def add_fav_button(
    keyboard: list[list[InlineKeyboardButton]],
    update: Update,
    transport: str,
    index: int,
    stop_id: str,
) -> None:
    user_id = tg_utils.uid(update)
    if user_id is not None and not database.favorite_cached(
        user_id, transport, stop_id
    ):
        keyboard.append(
            button(
                [
                    Button(
                        text="❤️ Guardar en Favoritos ❤️",
                        callback_data=f"fav_{user_id}_{transport}_{index}",
                    )
                ]
            )
        )
