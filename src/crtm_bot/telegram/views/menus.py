"""Navigation menus that build and send the bot inline keyboards."""

from telegram import Update

from crtm_bot.catalog import search
from crtm_bot.domain.transport import StationRef, parse_transport
from crtm_bot.telegram import arrival_texts, identity, replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.markup import favorites as fav_kb
from crtm_bot.telegram.markup import navigation as nav_kb


async def _favorite_items(
    context: CustomContext, update: Update
) -> list[tuple[StationRef, str]]:
    """Load the favorite stops of the user with their aliases.

    Favorites whose transport or stop is no longer known are skipped.

    Args:
        context: Telegram context holding the bot data and cache.
        update: Update of the user whose favorites are loaded.

    Returns:
        Pairs of stop reference and alias, in database order.
    """
    user_id = identity.uid(update)
    if user_id is None:
        return []
    cache = context.bot_data["cache"]
    favorites = await context.bot_data["db"].get_favorites(user_id)
    items: list[tuple[StationRef, str]] = []
    for fav in favorites:
        transport = parse_transport(fav.transport_id)
        if transport is None:
            continue
        ref = search.get_station(cache, transport, fav.stop_id)
        if ref is not None:
            items.append((ref, fav.alias))
    return items


async def weather_menu(update: Update, context: CustomContext) -> None:
    """Show the weather forecast with a refresh button.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data.
    """
    await replies.answer(update)
    text = await arrival_texts.weather_text(context)
    await replies.reply_or_edit(
        update, context.bot_data["db"], text, nav_kb.weather_kb()
    )


async def favorites_menu(update: Update, context: CustomContext) -> None:
    """Show the favorite stops of the user.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data and cache.
    """
    await replies.answer(update)
    items = await _favorite_items(context, update)
    text = (
        "Estas son tus paradas/estaciones en favoritos"
        if items
        else "No tienes paradas/estaciones en guardadas en favoritos"
    )
    await replies.reply_or_edit(
        update, context.bot_data["db"], text, fav_kb.favorites_kb(items)
    )


async def rename_menu(update: Update, context: CustomContext) -> None:
    """Show the favorite stops that can be renamed.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data and cache.
    """
    await replies.answer(update)
    items = await _favorite_items(context, update)
    text = (
        "Indícame la estación/parada que quieras renombrar"
        if items
        else "No tienes estaciones/paradas en guardadas en favoritos"
    )
    await replies.reply_or_edit(
        update, context.bot_data["db"], text, fav_kb.rename_kb(items)
    )
