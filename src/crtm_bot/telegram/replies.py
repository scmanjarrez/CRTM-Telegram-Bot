"""Async Telegram helpers to send, edit and answer messages."""

import logging
from contextlib import suppress

import telegram.error
from telegram import Bot, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode

from crtm_bot.db.repository import CRTMDatabase
from crtm_bot.telegram import messages

logger = logging.getLogger(__name__)


async def send(
    update: Update,
    db: CRTMDatabase,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Message | None:
    """Send a reply to the effective message of an update.

    The reply quotes the original message and has no web page preview.
    If the user has blocked the bot, the user is removed from the
    database.

    Args:
        update: Update whose effective message is replied to.
        db: Database used to remove users that blocked the bot.
        text: HTML text of the message.
        reply_markup: Optional inline keyboard attached to the message.

    Returns:
        The sent message, or None if it could not be sent.
    """
    message = update.effective_message
    if message is None:
        return None

    try:
        return await message.reply_html(
            text=text,
            do_quote=True,
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except telegram.error.Forbidden:
        await _blocked(db, message.chat.id)
        return None


async def send_bot(
    bot: Bot,
    db: CRTMDatabase,
    uid: int,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Message | None:
    """Send a HTML message to a chat using the bot instance.

    The message has no web page preview. If the user has blocked the
    bot, the user is removed from the database.

    Args:
        bot: Bot instance used to send the message.
        db: Database used to remove users that blocked the bot.
        uid: Chat identifier of the recipient.
        text: HTML text of the message.
        reply_markup: Optional inline keyboard attached to the message.

    Returns:
        The sent message, or None if it could not be sent.
    """
    try:
        return await bot.send_message(
            chat_id=uid,
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except telegram.error.Forbidden:
        await _blocked(db, uid)
        return None


async def edit(
    update: Update,
    msg: str,
    reply_markup: InlineKeyboardMarkup | None,
    *,
    disable_preview: bool = True,
) -> None:
    """Edit the callback query message or the effective message.

    Args:
        update: Update whose message is edited.
        msg: HTML text of the new message.
        reply_markup: Optional inline keyboard for the edited message.
        disable_preview: Whether to disable the web page preview.
    """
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


async def reply_or_edit(
    update: Update,
    db: CRTMDatabase,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    """Edit the message on callback queries, otherwise reply to it.

    Args:
        update: Update that triggered the response.
        db: Database used to remove users that blocked the bot.
        text: HTML text of the message.
        reply_markup: Optional inline keyboard attached to the message.
    """
    if update.callback_query is not None:
        await edit(update, text, reply_markup)
    else:
        await send(update, db, text, reply_markup)


async def _blocked(db: CRTMDatabase, user_id: int) -> None:
    """Remove a user that has blocked the bot from the database.

    Args:
        db: Database instance used to delete the user.
        user_id: Telegram identifier of the user.
    """
    await db.del_user(user_id)


async def answer(update: Update, text: str | None = None) -> None:
    """Answer a callback query, ignoring Telegram rejections.

    Args:
        update: Update whose callback query is answered.
        text: Optional notification text shown to the user.
    """
    if update.callback_query is not None:
        with suppress(telegram.error.BadRequest):
            await update.callback_query.answer(text)


async def not_started(update: Update, db: CRTMDatabase) -> None:
    """Send a reminder to start the bot with /start.

    Args:
        update: Update of the user that has not started the bot.
        db: Database used to remove users that blocked the bot.
    """
    await send(update, db, messages.NOT_STARTED)


async def not_started_gui(update: Update) -> None:
    """Edit the message with a reminder to start the bot with /start.

    Args:
        update: Update of the user that has not started the bot.
    """
    await edit(update, messages.NOT_STARTED, None)
