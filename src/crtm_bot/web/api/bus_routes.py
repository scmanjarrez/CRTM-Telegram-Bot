"""Bus route endpoints of the JSON API."""

from typing import Final

from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from crtm_bot.catalog.routes import BusTransport, find_routes, get_route
from crtm_bot.domain.cache import AppCache, BusCache
from crtm_bot.domain.routes import BusRoute
from crtm_bot.domain.transport import Transport, parse_transport
from crtm_bot.web.auth import require_user
from crtm_bot.web.http import ApiError, bot_data_of, json_ok
from crtm_bot.web.schemas import (
    RouteDto,
    RouteMatchDto,
    RouteMatchesDto,
    RouteStopDto,
    RouteVariantDto,
)

_MAX_CODE_LENGTH: Final[int] = 8


def _as_bus(transport: Transport | None) -> BusTransport | None:
    """Narrow a transport to a bus network.

    Args:
        transport: Parsed transport, or None if it was not supported.

    Returns:
        The bus transport, or None if it is not a bus network.
    """
    if transport == "emt":
        return "emt"
    if transport == "interurbanos":
        return "interurbanos"
    return None


def _bus_cache(cache: AppCache, transport: BusTransport) -> BusCache:
    """Return the bus cache of a bus network.

    Args:
        cache: Application cache holding the bus caches.
        transport: Bus network whose cache is requested.

    Returns:
        The bus cache of the given network.
    """
    return cache.emt if transport == "emt" else cache.interurbanos


def _stops_of(
    bus_cache: BusCache,
    stop_ids: tuple[int, ...],
) -> list[RouteStopDto]:
    """Resolve the stop identifiers of a variant into stop DTOs.

    Stop identifiers without a record in the cache are skipped.

    Args:
        bus_cache: Bus cache holding the station records.
        stop_ids: Public stop codes in travel order.

    Returns:
        Stops found in the cache, in the same order.
    """
    stops: list[RouteStopDto] = []
    for stop_id in stop_ids:
        station = bus_cache.station_id_map.get(stop_id)
        if station is None:
            continue
        stops.append(
            RouteStopDto(
                id=station.id,
                name=station.name,
                lat=station.lat,
                lon=station.lon,
            ),
        )
    return stops


def _route_dto(
    transport: BusTransport,
    route: BusRoute,
    bus_cache: BusCache,
) -> RouteDto:
    """Build the route DTO with all variants and resolved stops.

    Args:
        transport: Bus network of the route.
        route: Bus route to serialize.
        bus_cache: Bus cache used to resolve the stops of each variant.

    Returns:
        The route DTO with its variants.
    """
    variants = [
        RouteVariantDto(
            direction=variant.direction,
            headsign=variant.headsign,
            stops=_stops_of(bus_cache, variant.stop_ids),
        )
        for variant in route.variants
    ]
    return RouteDto(
        transport=transport,
        route_id=route.route_id,
        code=route.code,
        name=route.name,
        variants=variants,
    )


async def list_routes(request: Request) -> Response:
    """Find the bus lines matching a public line code.

    Args:
        request: Incoming HTTP request with the 'code' query parameter.

    Returns:
        A JSON response with the matching routes.

    Raises:
        ApiError: With status 400 when the code is missing or too long.
    """
    _ = await require_user(request)
    code = request.query_params.get("code", "").strip()
    if not 1 <= len(code) <= _MAX_CODE_LENGTH:
        msg = "Codigo de linea no valido."
        raise ApiError(400, "invalid_code", msg)

    cache = bot_data_of(request)["cache"]
    matches = find_routes(cache, code)
    return json_ok(
        RouteMatchesDto(
            routes=[
                RouteMatchDto(
                    transport=transport,
                    route_id=route.route_id,
                    code=route.code,
                    name=route.name,
                )
                for transport, route in matches
            ],
        ),
    )


async def get_bus_route(request: Request) -> Response:
    """Return a bus route with its variants and resolved stops.

    Args:
        request: Incoming HTTP request with the 'transport' and
            'route_id' path parameters.

    Returns:
        A JSON response with the route.

    Raises:
        ApiError: With status 404 when the transport is not a bus
            network or the route does not exist.
    """
    _ = await require_user(request)
    transport = _as_bus(parse_transport(str(request.path_params["transport"])))
    if transport is None:
        msg = "Transporte no encontrado."
        raise ApiError(404, "not_found", msg)

    cache = bot_data_of(request)["cache"]
    route = get_route(cache, transport, str(request.path_params["route_id"]))
    if route is None:
        msg = "Linea no encontrada."
        raise ApiError(404, "not_found", msg)
    return json_ok(_route_dto(transport, route, _bus_cache(cache, transport)))


routes: list[Route] = [
    Route("/routes", list_routes, methods=["GET"]),
    Route("/routes/{transport}/{route_id}", get_bus_route, methods=["GET"]),
]
"""Bus route endpoints mounted under /api."""
