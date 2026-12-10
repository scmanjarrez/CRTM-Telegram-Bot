"""Handlers that search nearby stops from the command or a location."""

from telegram import ReplyKeyboardRemove, Update

from crtm_bot.catalog.nearby import NearbyQuery
from crtm_bot.domain.transport import TRANSPORTS
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.views import nearby


@guards.started_only
async def nearby_command(update: Update, context: CustomContext) -> None:
    """Ask the user to share a location to search nearby stops.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await nearby.ask_location(update, context)


@guards.started_only
async def location(update: Update, context: CustomContext) -> None:
    """Search the stops near the location shared by the user.

    Updates without a location are ignored. The coordinate is never
    logged nor stored.

    Args:
        update: Update carrying the shared location.
        context: Telegram context holding the bot data.
    """
    message = update.message
    if message is None or message.location is None:
        return

    loc = message.location
    _ = await message.reply_text(
        "Buscando…",
        reply_markup=ReplyKeyboardRemove(),
    )
    query = NearbyQuery(loc.latitude, loc.longitude, TRANSPORTS, 500, 10)
    await nearby.show_nearby(update, context, query)
