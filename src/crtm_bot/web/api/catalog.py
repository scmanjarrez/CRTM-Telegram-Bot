"""Catalog endpoints: transports, lines, line stations and search."""

from typing import Final

from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from crtm_bot.catalog import browse, search
from crtm_bot.domain.transport import (
    TRANSPORT_LABEL,
    TRANSPORTS,
    StationRef,
    Transport,
    parse_transport,
)
from crtm_bot.web.auth import require_user
from crtm_bot.web.http import ApiError, bot_data_of, json_ok
from crtm_bot.web.schemas import (
    LinesDto,
    SearchDto,
    StationRefDto,
    StationsDto,
    TransportDto,
)

_HAS_LINES: Final[frozenset[Transport]] = frozenset({"metro", "cercanias"})
_MAX_QUERY_LENGTH: Final[int] = 64
_MAX_RESULTS: Final[int] = 30


def _dto(ref: StationRef) -> StationRefDto:
    """Convert a station reference into its API representation.

    Args:
        ref: Transport-agnostic station reference.

    Returns:
        DTO with the same transport, station identifier and name.
    """
    return StationRefDto(
        transport=ref.transport,
        station_id=ref.station_id,
        name=ref.name,
    )


def _transport_or_404(raw: str) -> Transport:
    """Parse a transport path parameter or fail with 404.

    Args:
        raw: Transport identifier received in the URL path.

    Returns:
        The matching transport.

    Raises:
        ApiError: With status 404 when the transport is not supported.
    """
    transport = parse_transport(raw)
    if transport is None:
        msg = "Transporte no encontrado."
        raise ApiError(404, "not_found", msg)
    return transport


async def transports_handler(request: Request) -> Response:
    """Return the transport networks available in the bot.

    Args:
        request: Incoming HTTP request.

    Returns:
        JSON object with the list of transports.
    """
    await require_user(request)
    transports = [
        TransportDto(
            id=transport,
            label=TRANSPORT_LABEL[transport],
            has_lines=transport in _HAS_LINES,
        ).model_dump(mode="json", by_alias=True)
        for transport in TRANSPORTS
    ]
    return JSONResponse({"transports": transports})


async def lines_handler(request: Request) -> Response:
    """Return the line identifiers of a transport network.

    Args:
        request: Incoming HTTP request with the transport path parameter.

    Returns:
        JSON response with the sorted line identifiers.

    Raises:
        ApiError: With status 404 when the transport is not supported.
    """
    await require_user(request)
    transport = _transport_or_404(str(request.path_params["transport"]))
    cache = bot_data_of(request)["cache"]
    return json_ok(
        LinesDto(lines=browse.list_lines(cache, transport)),
    )


async def line_stations_handler(request: Request) -> Response:
    """Return the stations served by a line.

    Args:
        request: Incoming HTTP request with transport and line path
            parameters.

    Returns:
        JSON response with the stations of the line.

    Raises:
        ApiError: With status 404 when the transport is not supported or
            the line does not exist in it.
    """
    await require_user(request)
    transport = _transport_or_404(str(request.path_params["transport"]))
    line = str(request.path_params["line"])
    cache = bot_data_of(request)["cache"]
    if line not in browse.list_lines(cache, transport):
        msg = "Línea no encontrada."
        raise ApiError(404, "not_found", msg)
    refs = browse.stations_of_line(cache, transport, line)
    return json_ok(
        StationsDto(stations=[_dto(ref) for ref in refs]),
    )


async def search_handler(request: Request) -> Response:
    """Search stations by name words or by public number.

    Numeric queries also look up the stop by its number first. Results
    are deduplicated and capped at 30 entries.

    Args:
        request: Incoming HTTP request with the 'q' and optional
            'transport' query parameters.

    Returns:
        JSON response with the matching stations.

    Raises:
        ApiError: With status 400 when 'q' or 'transport' is invalid.
    """
    await require_user(request)
    query = request.query_params.get("q", "").strip()
    if not 1 <= len(query) <= _MAX_QUERY_LENGTH:
        msg = "Parámetro q obligatorio de 1 a 64 caracteres."
        raise ApiError(400, "invalid_query", msg)

    networks: tuple[Transport, ...] = TRANSPORTS
    raw_transport = request.query_params.get("transport")
    if raw_transport is not None:
        transport = parse_transport(raw_transport)
        if transport is None:
            msg = "Parámetro transport no valido."
            raise ApiError(400, "invalid_transport", msg)
        networks = (transport,)

    cache = bot_data_of(request)["cache"]
    found: list[StationRef] = []
    if query.isdecimal():
        for network in networks:
            ref = search.find_stop_by_number(cache, network, query)
            if ref is not None:
                found.append(ref)
    words = query.split()
    for network in networks:
        found.extend(search.search_stations(cache, network, words))

    unique = list(dict.fromkeys(found))[:_MAX_RESULTS]
    return json_ok(
        SearchDto(results=[_dto(ref) for ref in unique]),
    )


routes: list[Route] = [
    Route("/transports", transports_handler, methods=["GET"]),
    Route("/lines/{transport}", lines_handler, methods=["GET"]),
    Route(
        "/lines/{transport}/{line}/stations",
        line_stations_handler,
        methods=["GET"],
    ),
    Route("/search", search_handler, methods=["GET"]),
]
"""Catalog routes mounted under /api."""
