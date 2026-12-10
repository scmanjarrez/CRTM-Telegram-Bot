"""Bus line views and the line command of the Telegram bot."""

from dataclasses import dataclass

from telegram import Update

from crtm_bot.catalog.routes import (
    BusTransport,
    decode_route_key,
    encode_route_key,
    find_routes,
    get_route,
)
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.formatting import routes as route_text
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup import routes as route_kb


@dataclass(slots=True, frozen=True)
class StopsPage:
    """Direction and page of a route stops list.

    Attributes:
        variant_idx: Index of the direction to show.
        page: Page of the stops list, starting at 0.
    """

    variant_idx: int
    page: int


async def _unavailable(update: Update, context: CustomContext) -> None:
    """Reply with the error shown when a route no longer exists.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data.
    """
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        route_text.format_route_unavailable(),
    )


@guards.started_only
async def line_command(update: Update, context: CustomContext) -> None:
    """Show the bus line matching a code typed after the command.

    Without arguments, shows the usage. With several matching lines,
    asks the user to choose one of them.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data and cache.
    """
    db = context.bot_data["db"]
    args = context.args or []
    if not args:
        await replies.send(update, db, route_text.format_routes_usage())
        return

    cache = context.bot_data["cache"]
    matches = find_routes(cache, args[0])
    if not matches:
        await replies.send(update, db, route_text.format_routes_not_found())
        return

    if len(matches) == 1:
        transport, route = matches[0]
        await show_route(
            update,
            context,
            transport,
            encode_route_key(route.route_id),
        )
        return

    await replies.send(
        update,
        db,
        "Hay varias líneas con ese código",
        route_kb.routes_choice_kb(matches),
    )


async def show_route(
    update: Update,
    context: CustomContext,
    transport: BusTransport,
    route_key: str,
) -> None:
    """Show the directions of a bus line or its only stops list.

    When the line has a single variant, its stops are shown directly.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data and cache.
        transport: Bus network the line belongs to.
        route_key: Encoded route key of the line.
    """
    await replies.answer(update)
    cache = context.bot_data["cache"]
    route = get_route(cache, transport, decode_route_key(route_key))
    if route is None:
        await _unavailable(update, context)
        return

    if len(route.variants) == 1:
        where = StopsPage(variant_idx=0, page=0)
        await show_route_stops(update, context, transport, route_key, where)
        return

    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        route_text.format_route_header(transport, route),
        route_kb.route_variants_kb(transport, route),
    )


async def show_route_stops(
    update: Update,
    context: CustomContext,
    transport: BusTransport,
    route_key: str,
    where: StopsPage,
) -> None:
    """Show one page of the stops of a direction of a bus line.

    Stops missing from the cache are skipped.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data and cache.
        transport: Bus network the line belongs to.
        route_key: Encoded route key of the line.
        where: Direction index and page of the stops list to show.
    """
    cache = context.bot_data["cache"]
    route = get_route(cache, transport, decode_route_key(route_key))
    if route is None or not 0 <= where.variant_idx < len(route.variants):
        await _unavailable(update, context)
        return

    variant = route.variants[where.variant_idx]
    bus_cache = cache.emt if transport == "emt" else cache.interurbanos
    stations = [
        bus_cache.station_id_map[stop_id]
        for stop_id in variant.stop_ids
        if stop_id in bus_cache.station_id_map
    ]
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        route_text.format_route_stops(transport, route, variant, stations),
        route_kb.route_stops_kb(
            transport, route, where.variant_idx, where.page, stations
        ),
    )
