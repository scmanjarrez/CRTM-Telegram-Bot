"""Build the Telegram texts for weather and stop arrival times.

Each public builder fetches data through the API clients stored in the
bot data and formats it. Failed requests return an unavailability notice
instead of raising.
"""

import logging
from typing import Final
from zoneinfo import ZoneInfo

import httpx2
from pydantic import ValidationError

from crtm_bot.apis.errors import ApiResponseError, ApiTokenRenewError
from crtm_bot.domain.transport import (
    BUS_TYPES,
    STOP_NOUN,
    TRANSPORT_LABEL,
    StationRef,
)
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.formatting.bicimad import format_bici
from crtm_bot.telegram.formatting.bus import format_bus
from crtm_bot.telegram.formatting.cercanias import format_cercanias
from crtm_bot.telegram.formatting.common import format_unavailable, stop_title
from crtm_bot.telegram.formatting.metro import format_metro
from crtm_bot.telegram.formatting.weather import format_weather

logger = logging.getLogger(__name__)

_API_ERRORS: Final = (
    httpx2.HTTPError,
    ApiResponseError,
    ApiTokenRenewError,
    ValidationError,
)
"""Errors that signal a failed request or an unexpected API payload."""

_WEATHER_TITLE: Final = "<b>Previsión meteorológica</b>"
"""Header shown when the weather forecast cannot be retrieved."""

_WEATHER_SERVICE: Final = "meteorología"
"""Service name shown when the weather forecast cannot be retrieved."""


async def weather_text(context: CustomContext) -> str:
    """Build the weather forecast text.

    Fetches the forecast from the MBC API and formats it. If the request
    fails, an unavailability notice is returned instead.

    Args:
        context: Telegram context holding the bot data managers.

    Returns:
        HTML message with the weather forecast or an error notice.
    """
    try:
        data = await context.bot_data["mbc"].fetch_weather()
    except _API_ERRORS:
        logger.exception("Failed to fetch the weather forecast")
        return format_unavailable(_WEATHER_TITLE, _WEATHER_SERVICE)
    tz = ZoneInfo(context.bot_data["config"].bot.timezone)
    return format_weather(data, tz)


def _not_found(ref: StationRef) -> str:
    """Build the message shown when a stop is not in the cache.

    Args:
        ref: Reference to the stop that was requested.

    Returns:
        HTML message stating that the stop does not exist.
    """
    noun = STOP_NOUN[ref.transport]
    return f"No existe la {noun} <b>{ref.name}</b>."


async def _bici_text(context: CustomContext, ref: StationRef) -> str:
    """Build the BiciMAD station status text.

    Args:
        context: Telegram context holding the bot data and cache.
        ref: Reference to the BiciMAD station.

    Returns:
        HTML message with the station status or a not-found notice.
    """
    cache = context.bot_data["cache"]
    bici = cache.bicimad.station_id_map.get(ref.station_id)
    if bici is None:
        return _not_found(ref)
    status = await context.bot_data["bicimad"].fetch_station_status(
        bici.api_id
    )
    return format_bici(bici.name, status)


async def _metro_text(context: CustomContext, ref: StationRef) -> str:
    """Build the Metro station arrival times text.

    Args:
        context: Telegram context holding the bot data and cache.
        ref: Reference to the Metro station.

    Returns:
        HTML message with the arrival times or a not-found notice.
    """
    cache = context.bot_data["cache"]
    metro = cache.metro.station_id_map.get(int(ref.station_id))
    if metro is None:
        return _not_found(ref)
    times = await context.bot_data["metro"].fetch_arrivals(
        metro.id_web, metro.id_parent
    )
    return format_metro(metro.name, times)


async def _cercanias_text(context: CustomContext, ref: StationRef) -> str:
    """Build the Cercanias station arrival times text.

    Args:
        context: Telegram context holding the bot data and cache.
        ref: Reference to the Cercanias station.

    Returns:
        HTML message with the arrival times or a not-found notice.
    """
    cache = context.bot_data["cache"]
    cerc = cache.cercanias.station_id_map.get(int(ref.station_id))
    if cerc is None:
        return _not_found(ref)
    times = await context.bot_data["mbc"].fetch_cercanias_arrivals(
        str(cerc.id)
    )
    return format_cercanias(cerc.name, times)


async def _bus_text(
    context: CustomContext,
    ref: StationRef,
    transport: BUS_TYPES,
) -> str:
    """Build the EMT or interurban bus stop arrival times text.

    Args:
        context: Telegram context holding the bot data and cache.
        ref: Reference to the bus stop, EMT or interurbanos.
        transport: Bus network of the stop.

    Returns:
        HTML message with the arrival times or a not-found notice.
    """
    cache = context.bot_data["cache"]
    bus_cache = cache.emt if transport == "emt" else cache.interurbanos
    bus = bus_cache.station_id_map.get(int(ref.station_id))
    if bus is None:
        return _not_found(ref)
    times = await context.bot_data["mbc"].fetch_bus_arrivals(
        transport, str(bus.id)
    )
    return format_bus(bus.name, ref.station_id, times, bus_cache.route_codes)


async def stop_text(context: CustomContext, ref: StationRef) -> str:
    """Build the arrival times text of a stop or station.

    Dispatches the request to the handler matching the transport of the
    stop. Failed requests return an unavailability notice instead.

    Args:
        context: Telegram context holding the bot data and cache.
        ref: Reference to the stop or station to query.

    Returns:
        HTML message with the arrival times or an error notice.
    """
    try:
        match ref.transport:
            case "bicimad":
                return await _bici_text(context, ref)
            case "metro":
                return await _metro_text(context, ref)
            case "cercanias":
                return await _cercanias_text(context, ref)
            case "emt" | "interurbanos":
                return await _bus_text(context, ref, ref.transport)
    except _API_ERRORS:
        logger.exception("Failed to fetch times for %s", ref.station_id)
        title = stop_title(ref.transport, ref.name)
        return format_unavailable(title, TRANSPORT_LABEL[ref.transport])
