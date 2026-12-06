"""Command handlers that manage the user account."""

from telegram import Update

from crtm_bot.telegram import identity, replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup.common import open_app_kb
from crtm_bot.telegram.messages import HELP, PRIVACY


async def start(update: Update, context: CustomContext) -> None:
    """Register the user and show the help message.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    user_id = identity.uid(update)
    if user_id is None:
        return

    db = context.bot_data["db"]
    cfg = context.bot_data["config"]
    text = HELP
    if not await db.user_exists(user_id):
        await db.add_user(user_id)
        text = f"Estupendo, ya podemos continuar.\n\n{HELP}"
    await replies.send(
        update,
        db,
        text,
        reply_markup=open_app_kb(cfg.webapp.url),
    )


@guards.started_only
async def remove(update: Update, context: CustomContext) -> None:
    """Delete all the information stored about the user.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    user_id = identity.uid(update)
    if user_id is None:
        return

    db = context.bot_data["db"]
    await db.del_user(user_id)
    await replies.send(
        update,
        db,
        "Se ha eliminado toda la información sobre ti.",
    )


async def privacy(update: Update, context: CustomContext) -> None:
    """Show the privacy policy.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await replies.send(update, context.bot_data["db"], PRIVACY)
