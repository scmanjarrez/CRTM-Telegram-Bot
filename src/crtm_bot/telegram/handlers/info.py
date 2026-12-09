"""Command handlers that show general information about the bot."""

from telegram import Update

from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup.common import open_app_kb
from crtm_bot.telegram.messages import DONATE, HELP
from crtm_bot.telegram.views import menus


@guards.started_only
async def menu(update: Update, context: CustomContext) -> None:
    """Show the interactive main menu.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await menus.main_menu(update, context)


@guards.started_only
async def weather(update: Update, context: CustomContext) -> None:
    """Show the weather menu.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await menus.weather_menu(update, context)


@guards.started_only
async def bot_help(update: Update, context: CustomContext) -> None:
    """Show the list of available commands.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    cfg = context.bot_data["config"]
    await replies.send(
        update,
        context.bot_data["db"],
        HELP,
        reply_markup=open_app_kb(cfg.webapp.url),
    )


@guards.started_only
async def donate(update: Update, context: CustomContext) -> None:
    """Show the donation link.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await replies.send(update, context.bot_data["db"], DONATE)
