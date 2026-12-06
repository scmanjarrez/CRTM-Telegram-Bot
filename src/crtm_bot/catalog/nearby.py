"""Find the transport stops closest to a geographic coordinate.

Pure functions over the in-memory transport caches. No I/O.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from crtm_bot.catalog.search import iter_stations, to_ref
from crtm_bot.domain import geo
from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.transport import StationRef, Transport


@dataclass(slots=True, frozen=True)
class NearbyStop:
    """A transport stop found within the search radius.

    Attributes:
        ref: Transport-agnostic reference to the stop.
        distance_m: Great-circle distance to the query point, in meters.
        lat: Latitude of the stop.
        lon: Longitude of the stop.
    """

    ref: StationRef
    distance_m: int
    lat: float
    lon: float


@dataclass(slots=True, frozen=True)
class NearbyQuery:
    """Search parameters for finding stops near a coordinate.

    Attributes:
        lat: Latitude of the query point, in decimal degrees.
        lon: Longitude of the query point, in decimal degrees.
        transports: Transport networks to search in.
        radius_m: Maximum distance from the query point, in meters.
        limit: Maximum number of stops to return.
    """

    lat: float
    lon: float
    transports: Sequence[Transport]
    radius_m: int
    limit: int


def find_nearby(cache: AppCache, query: NearbyQuery) -> list[NearbyStop]:
    """Return the stops closest to a coordinate, sorted by distance.

    Stops without valid coordinates are skipped. Metro stations are
    deduplicated by name, keeping the nearest occurrence of each name.

    Args:
        cache: In-memory cache of transport data.
        query: Coordinate, networks, radius and result limit to apply.

    Returns:
        At most 'query.limit' stops, nearest first.
    """
    stops: list[NearbyStop] = []
    for transport in query.transports:
        stops.extend(
            _candidates(
                cache,
                query.lat,
                query.lon,
                transport,
                radius_m=query.radius_m,
            )
        )
    stops.sort(key=lambda stop: stop.distance_m)
    return _dedupe_metro(stops)[: query.limit]


@dataclass(slots=True, frozen=True)
class BBox:
    """Geographic rectangle in decimal degrees.

    Attributes:
        west: Western longitude edge.
        south: Southern latitude edge.
        east: Eastern longitude edge.
        north: Northern latitude edge.
    """

    west: float
    south: float
    east: float
    north: float


@dataclass(slots=True, frozen=True)
class BBoxQuery:
    """Search parameters for finding stops inside a rectangle.

    Attributes:
        bbox: Rectangle to search inside, edges included.
        transports: Transport networks to search in.
        limit: Maximum number of stops to return.
    """

    bbox: BBox
    transports: Sequence[Transport]
    limit: int


def find_in_bbox(
    cache: AppCache,
    query: BBoxQuery,
) -> tuple[list[NearbyStop], bool]:
    """Return the stops inside a rectangle, sorted by distance to its center.

    Stops without valid coordinates are skipped. Metro stations are
    deduplicated by name, keeping the nearest occurrence of each name.

    Args:
        cache: In-memory cache of transport data.
        query: Rectangle, networks and result limit to apply.

    Returns:
        A tuple with at most 'query.limit' stops, nearest to the center
        first, and a flag that is True when more stops matched than the
        limit allows.
    """
    bbox = query.bbox
    center_lat = (bbox.south + bbox.north) / 2
    center_lon = (bbox.west + bbox.east) / 2
    stops: list[NearbyStop] = []
    for transport in query.transports:
        stops.extend(
            _in_bbox_candidates(
                cache,
                bbox,
                center_lat,
                center_lon,
                transport,
            )
        )
    stops.sort(key=lambda stop: stop.distance_m)
    kept = _dedupe_metro(stops)
    return kept[: query.limit], len(kept) > query.limit


def _in_bbox_candidates(
    cache: AppCache,
    bbox: BBox,
    center_lat: float,
    center_lon: float,
    transport: Transport,
) -> list[NearbyStop]:
    """Collect the stops of one transport network inside a rectangle.

    Args:
        cache: In-memory cache of transport data.
        bbox: Rectangle to keep stops inside of, edges included.
        center_lat: Latitude of the rectangle center, in degrees.
        center_lon: Longitude of the rectangle center, in degrees.
        transport: Transport network to read stops of.

    Returns:
        Stops of the transport inside the rectangle, in cache order.
    """
    stops: list[NearbyStop] = []
    for station in iter_stations(cache, transport):
        if station.lat == 0 or station.lon == 0:
            continue
        if not (
            bbox.west <= station.lon <= bbox.east
            and bbox.south <= station.lat <= bbox.north
        ):
            continue
        distance = geo.distance_m(
            center_lat,
            center_lon,
            station.lat,
            station.lon,
        )
        stops.append(
            NearbyStop(
                ref=to_ref(transport, station),
                distance_m=round(distance),
                lat=station.lat,
                lon=station.lon,
            )
        )
    return stops


def _candidates(
    cache: AppCache,
    lat: float,
    lon: float,
    transport: Transport,
    *,
    radius_m: int,
) -> list[NearbyStop]:
    """Collect the stops of one transport network within the radius.

    Args:
        cache: In-memory cache of transport data.
        lat: Latitude of the query point, in decimal degrees.
        lon: Longitude of the query point, in decimal degrees.
        transport: Transport network to read stops of.
        radius_m: Maximum distance from the query point, in meters.

    Returns:
        Stops of the transport within the radius, in cache order.
    """
    stops: list[NearbyStop] = []
    for station in iter_stations(cache, transport):
        if station.lat == 0 or station.lon == 0:
            continue
        distance = geo.distance_m(lat, lon, station.lat, station.lon)
        if distance > radius_m:
            continue
        stops.append(
            NearbyStop(
                ref=to_ref(transport, station),
                distance_m=round(distance),
                lat=station.lat,
                lon=station.lon,
            )
        )
    return stops


def _dedupe_metro(stops: list[NearbyStop]) -> list[NearbyStop]:
    """Keep only the first occurrence of each Metro station name.

    Args:
        stops: Stops sorted by distance, nearest first.

    Returns:
        The stops with duplicated Metro names removed, order preserved.
    """
    seen_names: set[str] = set()
    kept: list[NearbyStop] = []
    for stop in stops:
        if stop.ref.transport == "metro":
            if stop.ref.name in seen_names:
                continue
            seen_names.add(stop.ref.name)
        kept.append(stop)
    return kept
