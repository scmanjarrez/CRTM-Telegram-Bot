import logging
import unicodedata
from contextlib import suppress

import telegram.error
from telegram import Bot, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode

from crtm_bot import database

logger = logging.getLogger(__name__)


async def send(
    update: Update,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    quote: bool = True,
    disable_preview: bool = True,
) -> Message | None:
    """Sends message using the update object."""
    if update.effective_message is None:
        return None

    try:
        return await update.effective_message.reply_html(
            text=text,
            do_quote=quote,
            reply_markup=reply_markup,
            disable_web_page_preview=disable_preview,
        )
    except telegram.error.Forbidden:
        blocked(update.effective_message.chat.id)


async def send_bot(
    bot: Bot,
    uid: int,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    disable_preview: bool = True,
) -> Message | None:
    """Send message using the bot instance."""
    try:
        return await bot.send_message(
            chat_id=uid,
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
            disable_web_page_preview=disable_preview,
        )
    except telegram.error.Forbidden:
        blocked(uid)


async def edit(
    update: Update,
    msg: str,
    reply_markup: InlineKeyboardMarkup | None,
    *,
    disable_preview: bool = True,
) -> None:
    """Edits message."""
    with suppress(telegram.error.BadRequest):
        if update.callback_query is not None:
            await update.callback_query.edit_message_text(
                text=msg,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
                disable_web_page_preview=disable_preview,
            )
        elif update.effective_message is not None:
            await update.effective_message.edit_text(
                text=msg,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
                disable_web_page_preview=disable_preview,
            )


def uid(update: Update) -> int | None:
    if update.effective_message is None:
        return None

    return update.effective_message.chat.id


def blocked(uid: int) -> None:
    database.del_user(uid)


def normalize(word: str) -> str:
    """Normalizes a string by removing accents and converting to uppercase."""
    nfkd = unicodedata.normalize("NFKD", word)
    return "".join([c for c in nfkd if not unicodedata.combining(c)]).upper()


def is_int(text: str) -> bool:
    try:
        int(text)
    except ValueError:
        return False
    return True


def is_bus(transport: str) -> bool:
    """Checks if the transport is a bus."""
    return transport in CMD_TRANS["type_bus"]


async def _answer(update: Update, text: str | None = None):
    if update.callback_query is not None:
        with suppress(telegram.error.BadRequest):
            await update.callback_query.answer(text)


async def not_started(update: Update) -> None:
    """Sends message when user tries to interact with the bot without starting it."""
    await send(
        update, "Es necesario iniciar el bot con /start antes de continuar."
    )


async def not_started_gui(update: Update) -> None:
    """Sends message when user tries to interact with the bot without starting it, using edit_message_text."""
    await edit(
        update,
        "Es necesario iniciar el bot con /start antes de continuar.",
        None,
    )
