"""Pure search and lookup helpers over the in-memory transport caches."""

import unicodedata
from collections.abc import Iterable, Sequence

from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.stations import (
    BiciMadStation,
    BusStation,
    CercaniasStation,
    MetroStation,
)
from crtm_bot.domain.transport import StationRef, Transport

StationRecord = BiciMadStation | MetroStation | CercaniasStation | BusStation
"""Any station record stored in the transport caches."""


def normalize(text: str) -> str:
    """Normalize text for accent-insensitive, case-insensitive matching.

    Decomposes the text with NFKD, removes combining marks and converts
    the result to uppercase.

    Args:
        text: Text to normalize.

    Returns:
        Uppercase text without diacritics.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return stripped.upper()


def to_ref(transport: Transport, station: StationRecord) -> StationRef:
    """Build a transport-agnostic reference to a station.

    BiciMAD stations are identified by their public number, the rest by
    their stringified id.

    Args:
        transport: Transport network the station belongs to.
        station: Station record taken from the cache.

    Returns:
        Reference to the station.
    """
    if isinstance(station, BiciMadStation):
        station_id = station.number
    else:
        station_id = str(station.id)
    return StationRef(
        transport=transport, station_id=station_id, name=station.name
    )


def search_stations(
    cache: AppCache, transport: Transport, words: Sequence[str]
) -> list[StationRef]:
    """Find stations whose name contains all the given words.

    Both the words and the station names are normalized before matching.
    Metro results are deduplicated by name.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to search in.
        words: Words that must all appear in the station name.

    Returns:
        References to the matching stations.
    """
    needles = [normalize(word) for word in words]
    matches = [
        station
        for station in iter_stations(cache, transport)
        if all(needle in normalize(station.name) for needle in needles)
    ]
    return to_refs(transport, matches)


def find_stop_by_number(
    cache: AppCache, transport: Transport, number: str
) -> StationRef | None:
    """Find a stop by its public number or id.

    Only BiciMAD, EMT and interurban stops can be found this way.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to search in.
        number: BiciMAD station number or bus stop id.

    Returns:
        Reference to the stop, or None if it is not found or the transport
        does not support lookup by number.
    """
    if transport not in ("bicimad", "emt", "interurbanos"):
        return None
    return get_station(cache, transport, number)


def get_station(
    cache: AppCache, transport: Transport, station_id: str
) -> StationRef | None:
    """Look up a station by its identifier.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network the station belongs to.
        station_id: Station identifier as stored in the references.

    Returns:
        Reference to the station, or None if it is not found.
    """
    station = _lookup(cache, transport, station_id)
    if station is None:
        return None
    return to_ref(transport, station)


def get_record(
    cache: AppCache, transport: Transport, station_id: str
) -> StationRecord | None:
    """Look up the full station record by its identifier.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network the station belongs to.
        station_id: Station identifier as stored in the references.

    Returns:
        The station record, or None if it is not found.
    """
    return _lookup(cache, transport, station_id)


def iter_stations(
    cache: AppCache, transport: Transport
) -> Iterable[StationRecord]:
    """Return every station of a transport network.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network to read stations of.

    Returns:
        Iterable over all the station records of the transport.
    """
    if transport == "bicimad":
        return cache.bicimad.station_id_map.values()
    if transport == "metro":
        return cache.metro.station_id_map.values()
    if transport == "cercanias":
        return cache.cercanias.station_id_map.values()
    if transport == "emt":
        return cache.emt.station_id_map.values()
    return cache.interurbanos.station_id_map.values()


def to_refs(
    transport: Transport, stations: Iterable[StationRecord]
) -> list[StationRef]:
    """Convert station records to references, deduplicating Metro by name.

    Args:
        transport: Transport network the stations belong to.
        stations: Station records to convert.

    Returns:
        References in the same order as the input stations.
    """
    refs: list[StationRef] = []
    seen_names: set[str] = set()
    for station in stations:
        if transport == "metro":
            if station.name in seen_names:
                continue
            seen_names.add(station.name)
        refs.append(to_ref(transport, station))
    return refs


def _lookup(
    cache: AppCache, transport: Transport, station_id: str
) -> StationRecord | None:
    """Return the station stored under the given identifier.

    BiciMAD is keyed by its number; the other transports are keyed by
    integer id.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network the station belongs to.
        station_id: Station identifier as stored in the references.

    Returns:
        The station record, or None if it is not found.
    """
    if transport == "bicimad":
        return cache.bicimad.station_id_map.get(station_id)
    if not station_id.isdecimal():
        return None
    int_id = int(station_id)
    if transport == "metro":
        return cache.metro.station_id_map.get(int_id)
    if transport == "cercanias":
        return cache.cercanias.station_id_map.get(int_id)
    if transport == "emt":
        return cache.emt.station_id_map.get(int_id)
    return cache.interurbanos.station_id_map.get(int_id)
