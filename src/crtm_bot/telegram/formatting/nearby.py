"""Format the nearby stops search results as Telegram HTML.

Pure functions over the in-memory caches. No I/O or Telegram access.
"""

import html
from collections.abc import Sequence
from typing import Final

from crtm_bot.catalog.nearby import NearbyStop
from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.transport import TRANSPORT_EMOJI

_BUS_TRANSPORTS: Final[tuple[str, ...]] = ("emt", "interurbanos")
"""Transports whose stops list the bus lines serving them."""

_MAX_LINE_CODES: Final[int] = 6
"""Maximum number of bus line codes shown for a single stop."""


def _bus_lines(stop: NearbyStop, cache: AppCache) -> str:
    """Build the bus line codes suffix of a stop line.

    Args:
        stop: Bus stop whose line codes are shown.
        cache: Application cache holding the bus stop routes.

    Returns:
        Separator and escaped line codes, or an empty string when the
        stop serves no lines.
    """
    bus = cache.emt if stop.ref.transport == "emt" else cache.interurbanos
    codes = bus.stop_routes.get(int(stop.ref.station_id), ())
    if not codes:
        return ""
    shown = ", ".join(html.escape(code) for code in codes[:_MAX_LINE_CODES])
    more = "…" if len(codes) > _MAX_LINE_CODES else ""
    return f" · {shown}{more}"


def _stop_line(stop: NearbyStop, cache: AppCache) -> str:
    """Build the one-line summary of a nearby stop.

    Args:
        stop: Stop to summarize.
        cache: Application cache holding the bus stop routes.

    Returns:
        Emoji, escaped name, distance and, for bus stops, line codes.
    """
    emoji = TRANSPORT_EMOJI[stop.ref.transport]
    line = f"{emoji} {html.escape(stop.ref.name)} · {stop.distance_m} m"
    if stop.ref.transport in _BUS_TRANSPORTS:
        line += _bus_lines(stop, cache)
    return line


def format_nearby(
    stops: Sequence[NearbyStop],
    cache: AppCache,
    radius_m: int,
) -> str:
    """Format the nearby stops search result as Telegram HTML.

    Args:
        stops: Stops found within the search radius, nearest first.
        cache: Application cache holding the bus stop routes.
        radius_m: Search radius in meters, shown in the header.

    Returns:
        HTML message with a header and one line per stop, or a notice
        when no stop was found.
    """
    if not stops:
        return f"<b>Nada a menos de {radius_m} m.</b>"
    header = f"<b>Paradas a menos de {radius_m} m</b>\n"
    return header + "\n".join(_stop_line(stop, cache) for stop in stops)
