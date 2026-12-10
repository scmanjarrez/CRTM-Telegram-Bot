"""Navigation menus that build and send the bot inline keyboards."""

from telegram import Update

from crtm_bot.catalog import browse, search
from crtm_bot.domain.transport import StationRef, Transport, parse_transport
from crtm_bot.telegram import arrival_texts, identity, replies
from crtm_bot.telegram.callback_data import ALL_LINES
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.markup import favorites as fav_kb
from crtm_bot.telegram.markup import navigation as nav_kb

_TRAIN_TITLES: dict[str, str] = {
    "metro": "Metro",
    "cercanias": "Cercanías",
}
"""Display names of the transports that have lines."""


def _line_filter(line: str) -> str | None:
    """Translate the A-Z pseudo line into a search filter.

    Args:
        line: Line identifier, or ALL_LINES for all the stations.

    Returns:
        None when the line is ALL_LINES, otherwise the line itself.
    """
    return None if line == ALL_LINES else line


def _bus_help(transport: Transport) -> str:
    """Build the usage instructions of the command of a bus transport.

    Args:
        transport: Bus transport network whose command is explained.

    Returns:
        HTML text with the command usage and examples.
    """
    if transport == "bicimad":
        return (
            "Envía el nombre o número de la parada al comando /bici.\n\n"
            "<b>Ejemplos</b>:\n- /bici <code>casal</code>\n"
            "- /bici <code>77</code>"
        )
    if transport == "emt":
        return (
            "Envía el nombre o número de la parada al comando /emt.\n\n"
            "<b>Ejemplos</b>:\n- /emt <code>aluche</code>\n"
            "- /emt <code>658</code>"
        )
    return (
        "Envía el nombre o número de la parada al comando /interurbano.\n\n"
        "<b>Ejemplos</b>:\n- /interurbano <code>aluche</code>\n"
        "- /interurbano <code>10866</code>"
    )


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


async def main_menu(update: Update, context: CustomContext) -> None:
    """Show the main menu.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data.
    """
    await replies.answer(update)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "Menú",
        nav_kb.main_menu(app_url=context.bot_data["config"].webapp.url),
    )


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


async def train_menu(
    update: Update, context: CustomContext, transport: Transport
) -> None:
    """Show the lines of a transport that has lines.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data and cache.
        transport: Transport network whose lines are listed.
    """
    await replies.answer(update)
    lines = browse.list_lines(context.bot_data["cache"], transport)
    title = _TRAIN_TITLES.get(transport, transport)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        f"Líneas de {title}",
        nav_kb.lines_kb(transport, lines),
    )


async def line_menu(
    update: Update, context: CustomContext, transport: Transport, line: str
) -> None:
    """Show the initial letters of the stations of a line.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the line.
        line: Line identifier, or ALL_LINES for all the stations.
    """
    await replies.answer(update)
    initials = browse.list_initials(
        context.bot_data["cache"], transport, _line_filter(line)
    )
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        f"Estaciones de la Línea {line}",
        nav_kb.initials_kb(transport, line, initials),
    )


async def station_menu(
    update: Update,
    context: CustomContext,
    transport: Transport,
    line: str,
    initial: str,
) -> None:
    """Show the stations of a line that start with an initial.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the stations.
        line: Line identifier, or ALL_LINES for all the stations.
        initial: Initial letter the station names must start with.
    """
    await replies.answer(update)
    refs = browse.stations_by_initial(
        context.bot_data["cache"], transport, _line_filter(line), initial
    )
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        f"Estaciones de la Línea {line} ({initial})",
        nav_kb.stations_kb(transport, line, refs, initial=initial),
    )


async def bus_menu(
    update: Update, context: CustomContext, transport: Transport
) -> None:
    """Show the usage instructions of a bus transport command.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data.
        transport: Bus transport network whose command is explained.
    """
    await replies.answer(update)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        _bus_help(transport),
        nav_kb.back_menu_kb(),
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
