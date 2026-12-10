"""Pure browsing helpers that list lines and stations."""

from collections.abc import Iterable

from crtm_bot.catalog.search import (
    StationRecord,
    iter_stations,
    to_refs,
)
from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.line_order import cercanias_line_key, metro_line_key
from crtm_bot.domain.transport import StationRef, Transport


def list_lines(cache: AppCache, transport: Transport) -> list[str]:
    """List the lines of a transport network.

    Only Metro and Cercanias have lines; other transports return an empty
    list.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to list lines of.

    Returns:
        Sorted line names. Metro numeric lines come first by value.
    """
    if transport == "metro":
        return sorted(cache.metro.line_map, key=metro_line_key)
    if transport == "cercanias":
        return sorted(cache.cercanias.line_map, key=cercanias_line_key)
    return []


def list_initials(
    cache: AppCache, transport: Transport, line: str | None
) -> list[str]:
    """List the sorted initial letters of station names.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to list initials of.
        line: Line to restrict to (Metro and Cercanias only), or None for
            all stations of the transport.

    Returns:
        Sorted unique initials of the station names.
    """
    return sorted(
        {
            station.name[:1]
            for station in _scope(cache, transport, line)
            if station.name
        }
    )


def stations_by_initial(
    cache: AppCache, transport: Transport, line: str | None, initial: str
) -> list[StationRef]:
    """List stations whose name starts with the given initial.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to list stations of.
        line: Line to restrict to (Metro and Cercanias only), or None for
            all stations of the transport.
        initial: Initial letter the station names must start with.

    Returns:
        References to the matching stations, sorted by name.
    """
    matches = [
        station
        for station in _scope(cache, transport, line)
        if station.name[:1] == initial
    ]
    refs = to_refs(transport, matches)
    return sorted(refs, key=lambda ref: ref.name)


def stations_of_line(
    cache: AppCache, transport: Transport, line: str
) -> list[StationRef]:
    """List the stations served by a line of Metro or Cercanias.

    Stations come grouped by initial letter, in the order the cache
    stores them. That follows the source file, not the physical order of
    the line. Other transports have no lines and return an empty list.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network the line belongs to.
        line: Line name to list the stations of.

    Returns:
        References to the stations of the line, deduplicated by name for
        Metro.
    """
    if transport not in ("metro", "cercanias"):
        return []
    return to_refs(transport, _scope(cache, transport, line))


def _scope(
    cache: AppCache, transport: Transport, line: str | None
) -> Iterable[StationRecord]:
    """Return the stations of a transport, optionally filtered by line.

    The line filter is only honored by Metro and Cercanias.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to read stations of.
        line: Line to restrict to, or None for all stations.

    Returns:
        Iterable over the matching station records.
    """
    if line is None:
        return iter_stations(cache, transport)
    if transport == "metro":
        groups = cache.metro.line_map.get(line, {})
        return [station for group in groups.values() for station in group]
    if transport == "cercanias":
        groups = cache.cercanias.line_map.get(line, {})
        return [station for group in groups.values() for station in group]
    return iter_stations(cache, transport)
