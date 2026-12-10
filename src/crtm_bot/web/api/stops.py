"""Stop detail, arrivals and nearby stops endpoints of the JSON API."""

import logging
from collections.abc import Sequence

import httpx2
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from crtm_bot.apis.errors import ApiResponseError, ApiTokenRenewError
from crtm_bot.catalog.nearby import (
    BBox,
    BBoxQuery,
    NearbyQuery,
    NearbyStop,
    find_in_bbox,
    find_nearby,
)
from crtm_bot.catalog.search import (
    StationRecord,
    get_record,
    get_station,
    to_ref,
)
from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.favorites import FavoriteStop
from crtm_bot.domain.stations import (
    BusStation,
    CercaniasStation,
    MetroStation,
)
from crtm_bot.domain.transport import StationRef, Transport, parse_transport
from crtm_bot.services.arrivals import ArrivalsService, StopNotFoundError
from crtm_bot.web.auth import require_user
from crtm_bot.web.http import ApiError, bot_data_of, json_ok
from crtm_bot.web.schemas import (
    ArrivalDto,
    BiciDto,
    MapStopsDto,
    NearbyDto,
    NearbyRequest,
    NearbyStopDto,
    StationRefDto,
    StopArrivalsDto,
    StopDetailDto,
)

logger = logging.getLogger(__name__)

_NEARBY_LIMIT = 30
"""Maximum number of stops returned by the nearby endpoint."""

_MAP_STOPS_LIMIT = 400
"""Maximum number of stops returned by the map stops endpoint."""

_MAP_MAX_SIDE_DEG = 0.3
"""Maximum width or height, in degrees, of a map stops bounding box."""

_MAX_LAT = 90.0
"""Largest absolute latitude, in decimal degrees."""

_MAX_LON = 180.0
"""Largest absolute longitude, in decimal degrees."""


def stop_lines(
    cache: AppCache,
    transport: Transport,
    record: StationRecord,
) -> list[str]:
    """Return the line identifiers serving a stop.

    Args:
        cache: In-memory cache of transport data.
        transport: Transport network the stop belongs to.
        record: Station record taken from the cache.

    Returns:
        Line identifiers serving the stop, empty when unknown.
    """
    match transport:
        case "metro" if isinstance(record, MetroStation):
            return [record.line]
        case "cercanias" if isinstance(record, CercaniasStation):
            return list(record.line_ids)
        case "emt" | "interurbanos" if isinstance(record, BusStation):
            bus_cache = cache.emt if transport == "emt" else cache.interurbanos
            return list(bus_cache.stop_routes.get(record.id, ()))
        case _:
            return []


def _transport_of(request: Request) -> Transport:
    """Parse the transport path parameter of a request.

    Args:
        request: Incoming HTTP request with a 'transport' path parameter.

    Returns:
        The transport network named in the path.

    Raises:
        ApiError: With status 404 when the transport is unknown.
    """
    raw: str = request.path_params["transport"]
    transport = parse_transport(raw)
    if transport is None:
        msg = "Transporte no encontrado."
        raise ApiError(404, "not_found", msg)
    return transport


def _station_id_of(request: Request) -> str:
    """Return the stop identifier path parameter of a request.

    Args:
        request: Incoming HTTP request with an 'id' path parameter.

    Returns:
        The stop identifier as written in the path.
    """
    station_id: str = request.path_params["id"]
    return station_id


def _ref_dto(ref: StationRef) -> StationRefDto:
    """Convert a transport-agnostic stop reference into its DTO.

    Args:
        ref: Reference to the stop.

    Returns:
        The reference DTO serialized by the API.
    """
    return StationRefDto(
        transport=ref.transport,
        station_id=ref.station_id,
        name=ref.name,
    )


def _find_favorite(
    favorites: Sequence[FavoriteStop],
    transport: Transport,
    station_id: str,
) -> FavoriteStop | None:
    """Find the favorite entry of a stop.

    Args:
        favorites: Favorite stops of the user.
        transport: Transport network of the stop.
        station_id: Stop identifier within the transport.

    Returns:
        The matching favorite, or None if the stop is not a favorite.
    """
    return next(
        (
            fav
            for fav in favorites
            if fav.transport_id == transport and fav.stop_id == station_id
        ),
        None,
    )


async def stop_detail(request: Request) -> Response:
    """Return the detail of a stop, including its lines and favorite state.

    Args:
        request: Incoming HTTP request with 'transport' and 'id' path
            parameters.

    Returns:
        JSON response with the stop detail.

    Raises:
        ApiError: With status 404 when the stop is not found.
    """
    user = await require_user(request)
    transport = _transport_of(request)
    station_id = _station_id_of(request)
    bot_data = bot_data_of(request)
    cache = bot_data["cache"]
    record = get_record(cache, transport, station_id)
    if record is None:
        msg = "Parada no encontrada."
        raise ApiError(404, "not_found", msg)
    favorites = await bot_data["db"].get_favorites(user.id)
    favorite = _find_favorite(favorites, transport, station_id)
    dto = StopDetailDto(
        ref=_ref_dto(to_ref(transport, record)),
        lat=record.lat,
        lon=record.lon,
        lines=stop_lines(cache, transport, record),
        is_favorite=favorite is not None,
        alias=favorite.alias if favorite is not None else None,
    )
    return json_ok(dto)


async def stop_arrivals(request: Request) -> Response:
    """Return the upcoming arrivals of a stop.

    Args:
        request: Incoming HTTP request with 'transport' and 'id' path
            parameters.

    Returns:
        JSON response with the arrivals snapshot of the stop.

    Raises:
        ApiError: With status 404 when the stop is not found, or 502
            when the upstream transport API fails.
    """
    _ = await require_user(request)
    transport = _transport_of(request)
    station_id = _station_id_of(request)
    cache = bot_data_of(request)["cache"]
    ref = get_station(cache, transport, station_id)
    if ref is None:
        msg = "Parada no encontrada."
        raise ApiError(404, "not_found", msg)
    arrivals_service: ArrivalsService = request.app.state.arrivals
    try:
        snapshot = await arrivals_service.get(ref)
    except StopNotFoundError as err:
        msg = "Parada no encontrada."
        raise ApiError(404, "not_found", msg) from err
    except (
        httpx2.HTTPError,
        ApiResponseError,
        ApiTokenRenewError,
        ValidationError,
    ) as err:
        logger.exception("Failed to fetch stop arrivals")
        msg = "Servicio no disponible"
        raise ApiError(502, "upstream_unavailable", msg) from err
    bici = (
        None
        if snapshot.bici is None
        else BiciDto(
            active=snapshot.bici.active,
            bikes=snapshot.bici.bikes,
            docks=snapshot.bici.docks,
            total=snapshot.bici.total,
            address=snapshot.bici.address,
        )
    )
    dto = StopArrivalsDto(
        ref=_ref_dto(snapshot.ref),
        arrivals=[
            ArrivalDto(
                line=arrival.line,
                destination=arrival.destination,
                seconds=arrival.seconds,
                platform=arrival.platform,
                realtime=arrival.realtime,
            )
            for arrival in snapshot.arrivals
        ],
        bici=bici,
        fetched_at=snapshot.fetched_at,
    )
    return json_ok(dto)


async def nearby(request: Request) -> Response:
    """Return the stops closest to a coordinate.

    The request body is not logged because it contains the user location.

    Args:
        request: Incoming HTTP request with a NearbyRequest JSON body.

    Returns:
        JSON response with the nearby stops ordered by distance.

    Raises:
        ApiError: With status 422 when the body is not a valid request.
    """
    _ = await require_user(request)
    raw = await request.body()
    try:
        body = NearbyRequest.model_validate_json(raw)
    except ValidationError as err:
        msg = "Solicitud no valida."
        raise ApiError(422, "invalid_request", msg) from err
    cache = bot_data_of(request)["cache"]
    found = find_nearby(
        cache,
        NearbyQuery(
            lat=body.lat,
            lon=body.lon,
            transports=body.transports,
            radius_m=body.radius_m,
            limit=_NEARBY_LIMIT,
        ),
    )
    stops = [_nearby_stop_dto(cache, stop) for stop in found]
    return json_ok(NearbyDto(stops=stops))


def _parse_map_transports(raw: str) -> list[Transport]:
    """Parse the comma-separated transports query parameter of the map.

    Args:
        raw: Raw value of the 't' query parameter, such as 'emt,metro'.

    Returns:
        The transport networks named in the parameter, in order.

    Raises:
        ApiError: With status 400 when the parameter is empty or names an
            unknown transport.
    """
    transports: list[Transport] = []
    for part in raw.split(","):
        transport = parse_transport(part.strip())
        if transport is None:
            msg = "Transporte no valido."
            raise ApiError(400, "bad_request", msg)
        transports.append(transport)
    return transports


def _parse_bbox(raw: str) -> BBox:
    """Parse and validate the 'w,s,e,n' bounding box query parameter.

    Args:
        raw: Raw value of the 'bbox' query parameter, such as
            '-3.8,40.3,-3.6,40.5'.

    Returns:
        The validated bounding box.

    Raises:
        ApiError: With status 400 when the box is malformed, out of range,
            inverted, or larger than the allowed side length.
    """
    try:
        west, south, east, north = (float(part) for part in raw.split(","))
    except ValueError as err:
        msg = "Bounding box no valido."
        raise ApiError(400, "bad_request", msg) from err
    in_range = (
        -_MAX_LON <= west <= _MAX_LON
        and -_MAX_LON <= east <= _MAX_LON
        and -_MAX_LAT <= south <= _MAX_LAT
        and -_MAX_LAT <= north <= _MAX_LAT
    )
    if not in_range or west >= east or south >= north:
        msg = "Bounding box no valido."
        raise ApiError(400, "bad_request", msg)
    if east - west > _MAP_MAX_SIDE_DEG or north - south > _MAP_MAX_SIDE_DEG:
        msg = "Área demasiado grande"
        raise ApiError(400, "bad_request", msg)
    return BBox(west=west, south=south, east=east, north=north)


async def map_stops(request: Request) -> Response:
    """Return the stops inside a map viewport, nearest to its center first.

    Args:
        request: Incoming HTTP request with 't' and 'bbox' query
            parameters.

    Returns:
        JSON response with the stops inside the bounding box and whether
        the result was truncated.

    Raises:
        ApiError: With status 400 when the transports or the bounding box
            are invalid.
    """
    _ = await require_user(request)
    transports = _parse_map_transports(request.query_params.get("t", ""))
    bbox = _parse_bbox(request.query_params.get("bbox", ""))
    cache = bot_data_of(request)["cache"]
    found, truncated = find_in_bbox(
        cache,
        BBoxQuery(bbox=bbox, transports=transports, limit=_MAP_STOPS_LIMIT),
    )
    stops = [_nearby_stop_dto(cache, stop) for stop in found]
    return json_ok(MapStopsDto(stops=stops, truncated=truncated))


def _nearby_stop_dto(cache: AppCache, stop: NearbyStop) -> NearbyStopDto:
    """Build the DTO of a stop found by a spatial query.

    Args:
        cache: In-memory cache of transport data.
        stop: Stop found by 'find_nearby' or 'find_in_bbox'.

    Returns:
        The stop DTO, with its lines empty when the record is unknown.
    """
    record = get_record(cache, stop.ref.transport, stop.ref.station_id)
    lines = (
        [] if record is None else stop_lines(cache, stop.ref.transport, record)
    )
    return NearbyStopDto(
        ref=_ref_dto(stop.ref),
        distance_m=stop.distance_m,
        lat=stop.lat,
        lon=stop.lon,
        lines=lines,
    )


routes: list[Route] = [
    Route("/stops/{transport}/{id}", stop_detail, methods=["GET"]),
    Route(
        "/stops/{transport}/{id}/arrivals",
        stop_arrivals,
        methods=["GET"],
    ),
    Route("/nearby", nearby, methods=["POST"]),
    Route("/map/stops", map_stops, methods=["GET"]),
]
"""Routes of the stops, arrivals and nearby endpoints."""
