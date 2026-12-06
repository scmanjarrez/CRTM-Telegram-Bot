"""Transport plan views and the /planos command of the Telegram bot."""

import asyncio
import logging
from datetime import UTC, datetime
from enum import StrEnum

import telegram.error
from telegram import (
    Bot,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputFile,
    Update,
)
from telegram.constants import ChatAction

from crtm_bot.catalog.plans import (
    PlanCacheEntry,
    PlanDownloadError,
    fetch_plan,
    is_entry_fresh,
    save_plan_index,
)
from crtm_bot.settings import PlanEntry
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import BotData, CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup.common import build_markup, make_button

logger = logging.getLogger(__name__)


class PlanSendResult(StrEnum):
    """Outcome of sending a transport plan to a chat.

    Attributes:
        SENT: The plan was delivered to the chat.
        NOT_FOUND: The plan index is not in the configured plans list.
        UNAVAILABLE: The download failed and no usable cached copy exists.
    """

    SENT = "sent"
    NOT_FOUND = "not_found"
    UNAVAILABLE = "unavailable"


async def plans_menu(update: Update, context: CustomContext) -> None:
    """Show one button per configured transport plan.

    Shows a notice instead when no plan is configured.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data.
    """
    await replies.answer(update)
    plans = context.bot_data["config"].plans.plans
    if not plans:
        await replies.reply_or_edit(
            update,
            context.bot_data["db"],
            "No hay planos configurados",
        )
        return

    rows = [
        [make_button(entry.name, cb.plan(idx))]
        for idx, entry in enumerate(plans)
    ]
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "Selecciona un plano:",
        build_markup(rows),
    )


@guards.started_only
async def plans_command(update: Update, context: CustomContext) -> None:
    """Handle the /planos command by showing the plans menu.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await plans_menu(update, context)


async def _forget(bot_data: BotData, key: str) -> None:
    """Remove a plan from the index and persist the change.

    Args:
        bot_data: Application data holding the plan index and config.
        key: URL of the plan used as index key.
    """
    bot_data["plan_index"].pop(key, None)
    await save_plan_index(
        bot_data["config"].paths.plans_index_file,
        bot_data["plan_index"],
    )


async def _send_cached(
    bot: Bot,
    bot_data: BotData,
    chat_id: int,
    entry: PlanEntry,
    cached: PlanCacheEntry,
) -> bool:
    """Send a plan using its cached Telegram file_id.

    If Telegram rejects the file_id, the entry is removed from the index.

    Args:
        bot: Bot used to send the document.
        bot_data: Application data holding the plan index and config.
        chat_id: Chat identifier of the recipient.
        entry: Configured plan whose cached copy is sent.
        cached: Cached entry holding the file_id to send.

    Returns:
        True if the plan was sent, False otherwise.
    """
    key = str(entry.url)
    try:
        _ = await bot.send_document(
            chat_id,
            document=cached.file_id,
            caption=entry.name,
        )
    except telegram.error.BadRequest:
        logger.warning("Invalid cached file_id for plan %s", key)
        await _forget(bot_data, key)
        return False
    return True


async def _download_and_send(
    bot: Bot,
    bot_data: BotData,
    chat_id: int,
    key: str,
    entry: PlanEntry,
) -> PlanSendResult:
    """Download a plan, send it and store its file_id in the index.

    If the download fails, the stale cached copy is sent when available.
    The fetched_at timestamp of a stale entry is left untouched, so the
    next request retries the download.

    Args:
        bot: Bot used to send the document.
        bot_data: Application data holding the plan index and config.
        chat_id: Chat identifier of the recipient.
        key: URL of the plan used as index key.
        entry: Configured plan to download.

    Returns:
        SENT if a copy of the plan was delivered, UNAVAILABLE otherwise.
    """
    config = bot_data["config"]
    _ = await bot.send_chat_action(chat_id, ChatAction.UPLOAD_DOCUMENT)
    try:
        plan = await fetch_plan(entry, config.api.request_timeout)
    except PlanDownloadError as err:
        logger.warning("Plan download failed for %s: %s", key, err)
        stale = bot_data["plan_index"].get(key)
        if stale is not None and await _send_cached(
            bot, bot_data, chat_id, entry, stale
        ):
            return PlanSendResult.SENT
        return PlanSendResult.UNAVAILABLE

    sent = await bot.send_document(
        chat_id,
        document=InputFile(plan.content, filename=plan.filename),
        caption=entry.name,
    )
    if sent.document is not None:
        bot_data["plan_index"][key] = PlanCacheEntry(
            file_id=sent.document.file_id,
            fetched_at=datetime.now(UTC),
        )
        await save_plan_index(
            config.paths.plans_index_file,
            bot_data["plan_index"],
        )
    return PlanSendResult.SENT


async def send_plan(
    bot: Bot,
    bot_data: BotData,
    chat_id: int,
    index: int,
) -> PlanSendResult:
    """Send a transport plan, using the cache when it is fresh.

    A fresh cached file_id is sent without any request to the web. Otherwise
    the plan is downloaded under a per-URL lock and sent as a document. A
    rejected cached file_id is dropped and the plan is downloaded once.

    Args:
        bot: Bot used to send the document.
        bot_data: Application data holding the plans, cache and locks.
        chat_id: Chat identifier of the recipient.
        index: Position of the plan in the configured plans list.

    Returns:
        SENT if the plan was delivered, NOT_FOUND if the index is invalid,
        or UNAVAILABLE if the download failed and no usable copy exists.
    """
    plans = bot_data["config"].plans
    if not 0 <= index < len(plans.plans):
        return PlanSendResult.NOT_FOUND

    entry = plans.plans[index]
    key = str(entry.url)
    cached = bot_data["plan_index"].get(key)
    if (
        cached is not None
        and is_entry_fresh(cached, plans.ttl_days)
        and await _send_cached(bot, bot_data, chat_id, entry, cached)
    ):
        return PlanSendResult.SENT

    lock = bot_data["plan_locks"].setdefault(key, asyncio.Lock())
    async with lock:
        cached = bot_data["plan_index"].get(key)
        if (
            cached is not None
            and is_entry_fresh(cached, plans.ttl_days)
            and await _send_cached(bot, bot_data, chat_id, entry, cached)
        ):
            return PlanSendResult.SENT
        return await _download_and_send(bot, bot_data, chat_id, key, entry)


async def show_plan(
    update: Update,
    context: CustomContext,
    index: int,
) -> None:
    """Send a transport plan from a callback and report failures.

    Shows a download error with a web link when the plan cannot be delivered.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data.
        index: Position of the plan in the configured plans list.
    """
    await replies.answer(update)
    chat = update.effective_chat
    if chat is None:
        return

    result = await send_plan(context.bot, context.bot_data, chat.id, index)
    if result is not PlanSendResult.UNAVAILABLE:
        return

    entry = context.bot_data["config"].plans.plans[index]
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="Abrir plano en la web",
                    url=str(entry.url),
                )
            ],
        ]
    )
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "No se pudo descargar el plano",
        markup,
    )
