"""Command and text handlers for suggestions, reports and renames."""

import html
from typing import Literal

from telegram import Update

from crtm_bot.telegram import feedback, identity, replies
from crtm_bot.telegram.context import CustomContext, PendingAction
from crtm_bot.telegram.handlers import guards


def _set_pending(
    context: CustomContext, kind: Literal["suggest", "report"]
) -> None:
    """Store the pending feedback action of the user.

    Args:
        context: Telegram context holding the user data.
        kind: Kind of feedback expected in the next message.
    """
    if context.user_data is not None:
        context.user_data["pending"] = PendingAction(kind=kind)


@guards.started_only
async def suggest(update: Update, context: CustomContext) -> None:
    """Ask the user for a suggestion to store on the next message.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    _set_pending(context, "suggest")
    await replies.send(
        update,
        context.bot_data["db"],
        "Dime qué debería mejorar o añadir al bot, haré lo posible "
        "por implementarlo.",
    )


@guards.started_only
async def report(update: Update, context: CustomContext) -> None:
    """Ask the user for a problem report to store on the next message.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    _set_pending(context, "report")
    await replies.send(
        update,
        context.bot_data["db"],
        "Describe el problema que has encontrado.",
    )


async def text(update: Update, context: CustomContext) -> None:
    """Handle the plain text message that completes a pending action.

    Pending suggestions and reports are stored and forwarded to the
    admins. Pending renames update the alias of the favorite stop.

    Args:
        update: Update that carries the text message.
        context: Telegram context holding the bot data.
    """
    message = update.message
    user_id = identity.uid(update)
    if message is None or message.text is None or user_id is None:
        return
    if context.user_data is None:
        return

    pending = context.user_data.get("pending")
    if pending is None:
        return

    db = context.bot_data["db"]
    kind = pending.kind
    if kind == "rename":
        if pending.transport is not None and pending.station_id is not None:
            await db.rename_favorite(
                user_id,
                pending.transport,
                pending.station_id,
                message.text,
            )
        reply = "Favorito renombrado."
    else:
        await feedback.store_feedback(
            kind,
            message.text,
            context.bot_data["config"].paths,
        )
        label = "Sugerencia" if kind == "suggest" else "Problema"
        notice = (
            f"<b>{label}</b> de <code>{user_id}</code>:\n\n"
            f"{html.escape(message.text)}"
        )
        for admin_id in context.bot_data["config"].telegram.admin_ids:
            await replies.send_bot(context.bot, db, admin_id, notice)
        reply = "Gracias, lo he recibido."

    _ = context.user_data.pop("pending", None)
    await replies.send(update, db, reply)
