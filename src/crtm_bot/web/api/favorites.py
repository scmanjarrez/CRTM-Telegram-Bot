"""Identity and favorite stop endpoints of the JSON API."""

from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from crtm_bot.catalog.search import get_station
from crtm_bot.domain.transport import StationRef, Transport, parse_transport
from crtm_bot.web.auth import is_admin, require_user
from crtm_bot.web.http import ApiError, bot_data_of, json_ok
from crtm_bot.web.schemas import (
    FavoriteDto,
    FavoritesDto,
    FavoriteUpdate,
    MeDto,
    StationRefDto,
)


def _transport_or_404(raw: str) -> Transport:
    """Validate a transport path parameter.

    Args:
        raw: Transport identifier received in the URL path.

    Returns:
        The supported transport identifier.

    Raises:
        ApiError: With status 404 when the transport is not supported.
    """
    transport = parse_transport(raw)
    if transport is None:
        msg = "Transporte no encontrado."
        raise ApiError(404, "not_found", msg)
    return transport


def _ref_dto(ref: StationRef) -> StationRefDto:
    """Convert a stop reference into its API DTO.

    Args:
        ref: Transport-agnostic stop reference.

    Returns:
        The equivalent reference DTO.
    """
    return StationRefDto(
        transport=ref.transport,
        station_id=ref.station_id,
        name=ref.name,
    )


async def _read_update(request: Request) -> FavoriteUpdate:
    """Read the optional favorite update payload of a request.

    An empty body yields an update without alias.

    Args:
        request: Incoming HTTP request, possibly carrying a JSON body.

    Returns:
        The parsed favorite update.

    Raises:
        ApiError: With status 422 when the body is not a valid update.
    """
    raw = await request.body()
    if not raw.strip():
        return FavoriteUpdate()
    try:
        return FavoriteUpdate.model_validate_json(raw)
    except ValidationError as err:
        msg = "Cuerpo no valido."
        raise ApiError(422, "invalid_body", msg) from err


async def me(request: Request) -> Response:
    """Return the identity of the authenticated user.

    Args:
        request: Incoming HTTP request with the initData header.

    Returns:
        A JSON response with the user identity and admin flag.
    """
    user = await require_user(request)
    return json_ok(
        MeDto(
            id=user.id,
            first_name=user.first_name,
            is_admin=is_admin(request, user),
        ),
    )


async def list_favorites(request: Request) -> Response:
    """Return the favorite stops of the authenticated user.

    Favorites whose stop no longer exists in the catalog are omitted.

    Args:
        request: Incoming HTTP request with the initData header.

    Returns:
        A JSON response with the favorite stops.
    """
    user = await require_user(request)
    bot_data = bot_data_of(request)
    cache = bot_data["cache"]

    favorites: list[FavoriteDto] = []
    for fav in await bot_data["db"].get_favorites(user.id):
        transport = parse_transport(fav.transport_id)
        if transport is None:
            continue
        ref = get_station(cache, transport, fav.stop_id)
        if ref is None:
            continue
        favorites.append(FavoriteDto(ref=_ref_dto(ref), alias=fav.alias))
    return json_ok(FavoritesDto(favorites=favorites))


async def put_favorite(request: Request) -> Response:
    """Add a stop to the favorites or update its alias.

    The alias defaults to the stop name when the body omits it.

    Args:
        request: Incoming HTTP request with the 'transport' and 'id'
            path parameters and an optional FavoriteUpdate body.

    Returns:
        A JSON response with the stored favorite.

    Raises:
        ApiError: With status 404 when the stop does not exist.
    """
    user = await require_user(request)
    bot_data = bot_data_of(request)
    transport = _transport_or_404(str(request.path_params["transport"]))
    stop_id = str(request.path_params["id"])

    ref = get_station(bot_data["cache"], transport, stop_id)
    if ref is None:
        msg = "Parada no encontrada."
        raise ApiError(404, "not_found", msg)

    body = await _read_update(request)
    alias = body.alias or ref.name
    await bot_data["db"].add_favorite(user.id, transport, stop_id, alias)
    return json_ok(FavoriteDto(ref=_ref_dto(ref), alias=alias))


async def delete_favorite(request: Request) -> Response:
    """Remove a stop from the favorites of the authenticated user.

    Args:
        request: Incoming HTTP request with the 'transport' and 'id'
            path parameters.

    Returns:
        An empty response with status 204.
    """
    user = await require_user(request)
    bot_data = bot_data_of(request)
    transport = _transport_or_404(str(request.path_params["transport"]))
    stop_id = str(request.path_params["id"])

    await bot_data["db"].del_favorite(user.id, transport, stop_id)
    return Response(status_code=204)


routes: list[Route] = [
    Route("/me", me, methods=["GET"]),
    Route("/favorites", list_favorites, methods=["GET"]),
    Route("/favorites/{transport}/{id}", put_favorite, methods=["PUT"]),
    Route("/favorites/{transport}/{id}", delete_favorite, methods=["DELETE"]),
]
"""Identity and favorite endpoints mounted under /api."""
