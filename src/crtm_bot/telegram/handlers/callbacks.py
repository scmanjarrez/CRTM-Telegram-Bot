"""Dispatcher of the inline keyboard callbacks to the bot views."""

import logging
from typing import Final

from telegram import Update

from crtm_bot.catalog.nearby import NearbyQuery
from crtm_bot.catalog.routes import BusTransport
from crtm_bot.domain.transport import TRANSPORTS, Transport, parse_transport
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram import identity, replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import inline
from crtm_bot.telegram.views import fares, menus, nearby, plans, routes, stops

logger = logging.getLogger(__name__)

_LAT_BOUNDS: Final[tuple[float, float]] = (39.0, 42.0)
"""Latitude range accepted for a nearby search."""
_LON_BOUNDS: Final[tuple[float, float]] = (-5.0, -2.0)
"""Longitude range accepted for a nearby search."""
_NEARBY_RADII: Final[tuple[int, ...]] = (300, 500, 1000)
"""Search radii in meters offered by the nearby filter buttons."""
_NEARBY_LIMIT: Final[int] = 10
"""Maximum number of stops returned by a nearby search."""


async def _route_menu(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the menu view of a menu callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a menu view, False otherwise.
    """
    match data.action, data.args:
        case cb.Action.MAIN, ():
            await menus.main_menu(update, context)
        case cb.Action.WEATHER, ():
            await menus.weather_menu(update, context)
        case cb.Action.FAVORITES, ():
            await menus.favorites_menu(update, context)
        case cb.Action.RENAME_MENU, ():
            await menus.rename_menu(update, context)
        case cb.Action.TRAIN, (raw,) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.train_menu(update, context, transport)
        case cb.Action.LINE, (raw, line) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.line_menu(update, context, transport, line)
        case cb.Action.STATIONS, (raw, line, initial) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.station_menu(update, context, transport, line, initial)
        case cb.Action.BUS, (raw,) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.bus_menu(update, context, transport)
        case _:
            return False
    return True


async def _route_stop(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the stop view or favorite action of a stop callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a stop view, False otherwise.
    """
    match data.action, data.args:
        case cb.Action.TIME, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_stop(update, context, transport, station_id)
        case cb.Action.TIME_TRAIN, (raw, line, initial, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_train_stop(
                update,
                context,
                transport,
                station_id,
                stops.TrainNav(line=line, initial=initial),
            )
        case cb.Action.TIME_FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_favorite(update, context, transport, station_id)
        case cb.Action.FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.add_favorite(update, context, transport, station_id)
        case cb.Action.UNFAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.del_favorite(update, context, transport, station_id)
        case cb.Action.RENAME_FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.rename_favorite_prompt(
                update, context, transport, station_id
            )
        case _:
            return False
    return True


def _parse_float(raw: str) -> float | None:
    """Parse a floating point number from a callback argument.

    Args:
        raw: Text of the callback argument.

    Returns:
        The parsed number, or None if the text is not numeric.
    """
    try:
        value = float(raw)
    except ValueError:
        return None
    return value


def _parse_radius(raw: str) -> int | None:
    """Parse a nearby search radius from a callback argument.

    Args:
        raw: Text of the callback argument.

    Returns:
        The radius in meters if it is one of the offered radii, or None.
    """
    try:
        radius = int(raw)
    except ValueError:
        return None
    return radius if radius in _NEARBY_RADII else None


def _parse_index(raw: str, size: int) -> int | None:
    """Parse a list position from a callback argument.

    Args:
        raw: Text of the callback argument.
        size: Number of items that the position must index.

    Returns:
        The position if it lies inside the list, or None otherwise.
    """
    try:
        index = int(raw)
    except ValueError:
        return None
    return index if 0 <= index < size else None


def _parse_count(raw: str) -> int | None:
    """Parse a non-negative integer from a callback argument.

    Args:
        raw: Text of the callback argument.

    Returns:
        The parsed integer, or None if it is not numeric or negative.
    """
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value >= 0 else None


def _parse_bus(raw: str) -> BusTransport | None:
    """Narrow a raw identifier to a bus transport.

    Args:
        raw: Raw transport identifier from the callback.

    Returns:
        The bus transport, or None if the identifier is not a bus network.
    """
    if raw == "emt":
        return "emt"
    if raw == "interurbanos":
        return "interurbanos"
    return None


def _nearby_transports(raw: str) -> tuple[Transport, ...] | None:
    """Return the transports selected by a nearby filter argument.

    Args:
        raw: Filter argument, either 'all' or a transport identifier.

    Returns:
        All transports for 'all', a single transport, or None if invalid.
    """
    if raw == "all":
        return TRANSPORTS
    transport = parse_transport(raw)
    if transport is None:
        return None
    return (transport,)


def _nearby_query(
    lat_raw: str,
    lon_raw: str,
    transport_raw: str,
    radius_raw: str,
) -> NearbyQuery | None:
    """Build the nearby search from the arguments of a callback.

    Coordinates are validated but never logged.

    Args:
        lat_raw: Latitude argument of the callback.
        lon_raw: Longitude argument of the callback.
        transport_raw: Transport filter argument of the callback.
        radius_raw: Radius argument of the callback, in meters.

    Returns:
        The nearby search query, or None if any argument is invalid.
    """
    lat = _parse_float(lat_raw)
    lon = _parse_float(lon_raw)
    transports = _nearby_transports(transport_raw)
    radius = _parse_radius(radius_raw)
    if lat is None or lon is None or transports is None or radius is None:
        return None
    if not (
        _LAT_BOUNDS[0] <= lat <= _LAT_BOUNDS[1]
        and _LON_BOUNDS[0] <= lon <= _LON_BOUNDS[1]
    ):
        return None
    return NearbyQuery(
        lat=lat,
        lon=lon,
        transports=transports,
        radius_m=radius,
        limit=_NEARBY_LIMIT,
    )


async def _route_nearby(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the nearby stops views of a nearby callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a nearby view, False otherwise.
    """
    match data.action, data.args:
        case cb.Action.NEARBY, (lat, lon, flt, radius):
            query = _nearby_query(lat, lon, flt, radius)
            if query is None:
                return False
            await nearby.show_nearby(update, context, query)
        case _:
            return False
    return True


async def _route_bus(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the venue and bus line views of a callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a venue or bus line view, False
        otherwise.
    """
    match data.action, data.args:
        case cb.Action.VENUE, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.send_venue(update, context, transport, station_id)
        case cb.Action.ROUTE, (raw, key):
            bus = _parse_bus(raw)
            if bus is None:
                return False
            await routes.show_route(update, context, bus, key)
        case cb.Action.ROUTE_STOPS, (raw, key, idx, page):
            bus = _parse_bus(raw)
            variant_idx = _parse_count(idx)
            page_idx = _parse_count(page)
            if bus is None or variant_idx is None or page_idx is None:
                return False
            where = routes.StopsPage(variant_idx=variant_idx, page=page_idx)
            await routes.show_route_stops(update, context, bus, key, where)
        case _:
            return False
    return True


async def _route_docs(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the plans and fares views of a callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a plans or fares view, False otherwise.
    """
    match data.action, data.args:
        case cb.Action.PLANS, ():
            await plans.plans_menu(update, context)
        case cb.Action.PLAN, (raw,):
            total = len(context.bot_data["config"].plans.plans)
            index = _parse_index(raw, total)
            if index is None:
                return False
            await plans.show_plan(update, context, index)
        case cb.Action.FARES, ():
            await fares.fares_menu(update, context)
        case cb.Action.FARES, (raw,):
            total = len(context.bot_data["fares"].groups)
            index = _parse_index(raw, total)
            if index is None:
                return False
            await fares.show_fares_group(update, context, index)
        case _:
            return False
    return True


async def _route_extra(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the view of a nearby, venue, bus route, plan or fare callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a view, False otherwise.
    """
    if await _route_nearby(update, context, data):
        return True
    if await _route_bus(update, context, data):
        return True
    return await _route_docs(update, context, data)


async def _route(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the view of the action of a decoded callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action and its arguments matched a view, False if
        the number or the value of the arguments is not valid.
    """
    if await _route_menu(update, context, data):
        return True
    if await _route_stop(update, context, data):
        return True
    return await _route_extra(update, context, data)


def _log_ref(data: cb.CallbackData, raw: str) -> str:
    """Return the text of a callback that is safe to log.

    Nearby callbacks carry coordinates, so only their action is logged.

    Args:
        data: Decoded callback.
        raw: Encoded callback string received from Telegram.

    Returns:
        The action name for nearby callbacks, or the raw string.
    """
    if data.action is cb.Action.NEARBY:
        return data.action.value
    return raw


async def button_handler(update: Update, context: CustomContext) -> None:
    """Handle a press on an inline keyboard button.

    Callbacks of inline messages refresh the arrival times in place.
    Other callbacks require a registered user and are routed to the
    view of their action. Invalid callbacks are ignored.

    Args:
        update: Update carrying the callback query.
        context: Telegram context holding the bot data and cache.
    """
    query = update.callback_query
    if query is None or not isinstance(query.data, str):
        return

    if query.inline_message_id is not None:
        await inline.edit_text(
            update, context, query.inline_message_id, query.data
        )
        return

    user_id = identity.uid(update)
    if user_id is None:
        return

    if not await context.bot_data["db"].user_exists(user_id):
        await replies.not_started_gui(update)
        return

    try:
        data = cb.CallbackData.parse(query.data)
    except ValueError:
        logger.warning("Ignored invalid callback: %r", query.data)
        await replies.answer(update)
        return

    try:
        routed = await _route(update, context, data)
    except ValueError:
        logger.exception(
            "Failed to handle callback %r", _log_ref(data, query.data)
        )
        await replies.answer(update, "Ha ocurrido un error")
        return

    if not routed:
        logger.warning(
            "Ignored callback with invalid args: %r",
            _log_ref(data, query.data),
        )
        await replies.answer(update)
