"""Read-only information endpoints: weather, fares and transport plans."""

from typing import Final, Literal
from urllib.parse import urlsplit

import httpx2
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import FileResponse, Response
from starlette.routing import Route

from crtm_bot.apis.errors import ApiResponseError, ApiTokenRenewError
from crtm_bot.apis.mbc.weather_schemas import WeatherSnapshot
from crtm_bot.catalog.plan_cache import cached_plan_path
from crtm_bot.catalog.plans import PlanDownloadError
from crtm_bot.domain.fares import FareTable
from crtm_bot.settings import PlanEntry
from crtm_bot.telegram.views.plans import PlanSendResult, send_plan
from crtm_bot.web.auth import require_user
from crtm_bot.web.http import ApiError, bot_data_of, json_ok, ptb_of
from crtm_bot.web.schemas import (
    FareGroupDto,
    FareItemDto,
    FaresDto,
    PlanDto,
    PlansDto,
    WeatherDto,
    WeatherSnapshotDto,
)

_API_ERRORS: Final = (
    httpx2.HTTPError,
    ApiResponseError,
    ApiTokenRenewError,
    ValidationError,
)
"""Errors that signal a failed upstream request or an unexpected payload."""


def _snapshot_dto(snapshot: WeatherSnapshot) -> WeatherSnapshotDto:
    """Map a weather snapshot from the MBC API to its API DTO.

    Args:
        snapshot: Weather snapshot returned by the MBC client.

    Returns:
        The equivalent weather snapshot DTO.
    """
    precip_probability = snapshot.precip_probability
    return WeatherSnapshotDto(
        summary=snapshot.summary,
        humidity=snapshot.humidity,
        precip_probability=(
            None
            if precip_probability is None
            else round(precip_probability * 100)
        ),
        temperature=snapshot.temperature,
        temp_min=snapshot.temp_min,
        temp_max=snapshot.temp_max,
        unix_time=snapshot.unix_time,
        icon_id=snapshot.icon_id,
        weather_condition_code=snapshot.weather_condition_code,
        felt_temperature=snapshot.felt_temperature,
        dew_point=snapshot.dew_point,
        pressure=snapshot.pressure,
        uvi=snapshot.uvi,
        clouds=snapshot.clouds,
        visibility=snapshot.visibility,
        wind_bearing=snapshot.wind_bearing,
        wind_speed=snapshot.wind_speed,
        wind_gust=snapshot.wind_gust,
        rain=snapshot.rain,
        snow=snapshot.snow,
        sunrise_unix_time=snapshot.sunrise_unix_time,
        sunset_unix_time=snapshot.sunset_unix_time,
    )


def _fares_dto(table: FareTable) -> FaresDto:
    """Map the fare table loaded from disk to its API DTO.

    Args:
        table: Fare table stored in the bot data.

    Returns:
        The equivalent fares DTO, with the source as a plain string.
    """
    return FaresDto(
        valid_from=table.valid_from,
        source=str(table.source),
        groups=[
            FareGroupDto(
                name=group.name,
                items=[
                    FareItemDto(
                        name=item.name,
                        price=item.price,
                        note=item.note,
                    )
                    for item in group.items
                ],
            )
            for group in table.groups
        ],
    )


def _plan_kind(entry: PlanEntry) -> Literal["pdf", "image"]:
    """Return the kind of file of a plan entry.

    Args:
        entry: Plan configuration entry.

    Returns:
        The explicit kind of the entry, or 'pdf' when the URL path ends
        in '.pdf' (case-insensitive), 'image' otherwise.
    """
    if entry.kind is not None:
        return entry.kind
    path = urlsplit(str(entry.url)).path.lower()
    return "pdf" if path.endswith(".pdf") else "image"


def _plans_dto(plans: list[PlanEntry]) -> PlansDto:
    """Build the plans DTO from the configured plan entries.

    Args:
        plans: Plans configured in the settings file.

    Returns:
        The DTO listing each plan, with its kind and direct URL only
        when public.
    """
    return PlansDto(
        plans=[
            PlanDto(
                index=idx,
                name=entry.name,
                kind=_plan_kind(entry),
                direct_url=(
                    str(entry.url) if entry.user_agent is None else None
                ),
            )
            for idx, entry in enumerate(plans)
        ]
    )


async def weather(request: Request) -> Response:
    """Return the current weather and the forecast from the MBC API.

    Args:
        request: Incoming HTTP request.

    Returns:
        A JSON response with the weather DTO.

    Raises:
        ApiError: With status 502 when the upstream API fails.
    """
    _ = await require_user(request)
    try:
        data = await bot_data_of(request)["mbc"].fetch_weather()
    except _API_ERRORS as err:
        msg = "No se pudo obtener el tiempo."
        raise ApiError(502, "upstream_unavailable", msg) from err
    return json_ok(
        WeatherDto(
            now=_snapshot_dto(data.now_data),
            hours=[_snapshot_dto(s) for s in data.next_hours_data.items],
            days=[_snapshot_dto(s) for s in data.next_days_data.items],
        )
    )


async def fares(request: Request) -> Response:
    """Return the fare table of the transport network.

    Args:
        request: Incoming HTTP request.

    Returns:
        A JSON response with the fares DTO.
    """
    _ = await require_user(request)
    return json_ok(_fares_dto(bot_data_of(request)["fares"]))


async def plans(request: Request) -> Response:
    """Return the configured transport plans.

    Args:
        request: Incoming HTTP request.

    Returns:
        A JSON response with the plans DTO.
    """
    _ = await require_user(request)
    return json_ok(_plans_dto(bot_data_of(request)["config"].plans.plans))


async def send_plan_route(request: Request) -> Response:
    """Send a configured transport plan to the requesting user.

    Args:
        request: Incoming HTTP request with the plan index in its path.

    Returns:
        An empty 202 response when the plan was sent.

    Raises:
        ApiError: With status 404 when the index is unknown, or 502 when
            the plan cannot be downloaded.
    """
    user = await require_user(request)
    idx = int(request.path_params["idx"])
    result = await send_plan(
        ptb_of(request).bot,
        bot_data_of(request),
        user.id,
        idx,
    )
    if result is PlanSendResult.NOT_FOUND:
        msg = "Plano no encontrado."
        raise ApiError(404, "not_found", msg)
    if result is PlanSendResult.UNAVAILABLE:
        msg = "No se pudo descargar el plano."
        raise ApiError(502, "upstream_unavailable", msg)
    return Response(status_code=202)


async def plan_file(request: Request) -> Response:
    """Serve the cached file of a configured transport plan.

    Args:
        request: Incoming HTTP request with the plan index in its path.

    Returns:
        A file response with the plan content and its media type.

    Raises:
        ApiError: With status 404 when the index is unknown, or 502 when
            the plan cannot be downloaded.
    """
    _ = await require_user(request)
    config = bot_data_of(request)["config"]
    entries = config.plans.plans
    idx = int(request.path_params["idx"])
    if not 0 <= idx < len(entries):
        msg = "Plano no encontrado."
        raise ApiError(404, "not_found", msg)
    try:
        cached = await cached_plan_path(
            entries[idx],
            config.paths.plans_cache_dir,
            config.plans.ttl_days,
            config.api.request_timeout,
        )
    except PlanDownloadError as err:
        msg = "No se pudo descargar el plano."
        raise ApiError(502, "upstream_unavailable", msg) from err
    return FileResponse(
        cached.path,
        media_type=cached.media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )


routes: list[Route] = [
    Route("/weather", weather, methods=["GET"]),
    Route("/fares", fares, methods=["GET"]),
    Route("/plans", plans, methods=["GET"]),
    Route("/plans/{idx:int}/send", send_plan_route, methods=["POST"]),
    Route("/plans/{idx:int}/file", plan_file, methods=["GET"]),
]
"""Information routes mounted under /api."""
