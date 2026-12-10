"""Nearby stops views of the Telegram bot."""

from typing import Literal

from telegram import Update

from crtm_bot.catalog.nearby import NearbyQuery, find_nearby
from crtm_bot.domain.transport import TRANSPORTS, Transport
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.formatting.nearby import format_nearby
from crtm_bot.telegram.markup.nearby import ask_location_kb, nearby_kb


async def ask_location(update: Update, context: CustomContext) -> None:
    """Ask the user to share a location to search nearby stops.

    The request is sent with a one-time keyboard that shares the
    location. Nothing is sent when the update has no chat.

    Args:
        update: Update that triggered the request.
        context: Telegram context holding the bot.
    """
    await replies.answer(update)
    chat = update.effective_chat
    if chat is None:
        return

    _ = await context.bot.send_message(
        chat_id=chat.id,
        text="Comparte tu ubicación para buscar paradas cercanas.",
        reply_markup=ask_location_kb(),
    )


async def show_nearby(
    update: Update,
    context: CustomContext,
    query: NearbyQuery,
) -> None:
    """Show the stops found around a coordinate with filter buttons.

    The coordinate is never logged nor stored.

    Args:
        update: Update that triggered the search.
        context: Telegram context holding the bot data and cache.
        query: Coordinate, networks, radius and limit of the search.
    """
    await replies.answer(update)
    transport_filter: Transport | Literal["all"] = (
        "all"
        if len(query.transports) == len(TRANSPORTS)
        else query.transports[0]
    )
    cache = context.bot_data["cache"]
    stops = find_nearby(cache, query)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        format_nearby(stops, cache, query.radius_m),
        nearby_kb(
            stops,
            query.lat,
            query.lon,
            transport_filter,
            query.radius_m,
        ),
    )
