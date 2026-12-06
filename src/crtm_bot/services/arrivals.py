"""Fetch, normalize and cache stop arrivals for the web API.

Each transport has its own fetcher that translates the API payload into
the normalized models of crtm_bot.domain.arrivals. Results are cached per
stop for the configured TTL. Errors are never cached and propagate to the
caller.
"""

import asyncio
import logging
import time
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Final

from crtm_bot.apis.metro.schemas import MetroTrainTime
from crtm_bot.domain.arrivals import Arrival, BiciAvailability, StopArrivals
from crtm_bot.domain.line_order import bus_line_key
from crtm_bot.domain.transport import BUS_TYPES, StationRef, Transport

if TYPE_CHECKING:
    from crtm_bot.telegram.context import BotData

logger = logging.getLogger(__name__)

_SECONDS_PER_MINUTE: Final = 60
"""Number of seconds in one minute."""

_STALE_AFTER: Final = timedelta(minutes=1)
"""Age after which a zero-minute Metro estimate is considered stale."""

type _CacheKey = tuple[Transport, str]
"""Cache key identifying a stop by transport and station identifier."""


class StopNotFoundError(LookupError):
    """Raised when a stop is missing from the in-memory station cache.

    The web API translates this error into a not-found response.
    """


def _not_found(ref: StationRef) -> StopNotFoundError:
    """Build the error raised when a stop is not in the cache.

    Args:
        ref: Reference to the stop that was requested.

    Returns:
        Exception describing the missing stop.
    """
    msg = f"No existe la parada {ref.transport} {ref.station_id}"
    return StopNotFoundError(msg)


def _in_line_order(arrivals: Iterable[Arrival]) -> tuple[Arrival, ...]:
    """Sort arrivals by line, keeping the original order within a line.

    Args:
        arrivals: Arrivals to sort.

    Returns:
        Arrivals ordered by line with numeric codes first.
    """
    return tuple(
        sorted(arrivals, key=lambda arrival: bus_line_key(arrival.line))
    )


def _metro_arrival(
    train: MetroTrainTime,
    minutes: int | None,
    now: datetime,
) -> Arrival:
    """Build the arrival of a Metro train from a waiting time.

    Args:
        train: Train estimate the waiting time belongs to.
        minutes: Minutes until the train arrives, if known.
        now: Reference instant used to detect stale estimates.

    Returns:
        Normalized arrival, with seconds None when unknown or stale.
    """
    seconds: int | None = None
    is_stale = minutes == 0 and now - train.emitted_at >= _STALE_AFTER
    if minutes is not None and not is_stale:
        seconds = minutes * _SECONDS_PER_MINUTE
    return Arrival(
        line=train.line,
        destination=train.direction,
        seconds=seconds,
        platform=train.platform,
    )


async def _fetch_metro(
    bot_data: "BotData",
    ref: StationRef,
) -> tuple[Arrival, ...]:
    """Fetch and normalize the arrivals of a Metro station.

    Args:
        bot_data: Application data holding the cache and API clients.
        ref: Reference to the Metro station.

    Returns:
        Normalized arrivals ordered by line.

    Raises:
        StopNotFoundError: If the station is not in the cache.
    """
    metro = bot_data["cache"].metro.station_id_map.get(int(ref.station_id))
    if metro is None:
        raise _not_found(ref)
    data = await bot_data["metro"].fetch_arrivals(
        metro.id_web, metro.id_parent
    )
    if not data.trains and metro.id_parent is not None:
        # The client skips the parent fallback at interchange stations.
        data = await bot_data["metro"].fetch_arrivals(
            str(metro.id_parent), None
        )
    now = datetime.now(tz=UTC)
    arrivals: list[Arrival] = []
    for train in data.trains:
        arrivals.append(_metro_arrival(train, train.next_minutes, now))
        if train.following_minutes is not None:
            arrivals.append(
                _metro_arrival(train, train.following_minutes, now)
            )
    return _in_line_order(arrivals)


async def _fetch_bus(
    bot_data: "BotData",
    ref: StationRef,
    transport: BUS_TYPES,
) -> tuple[Arrival, ...]:
    """Fetch and normalize the arrivals of an EMT or interurban stop.

    Args:
        bot_data: Application data holding the cache and API clients.
        ref: Reference to the bus stop.
        transport: Bus network of the stop.

    Returns:
        Normalized arrivals ordered by line.

    Raises:
        StopNotFoundError: If the stop is not in the cache.
    """
    cache = bot_data["cache"]
    bus_cache = cache.emt if transport == "emt" else cache.interurbanos
    bus = bus_cache.station_id_map.get(int(ref.station_id))
    if bus is None:
        raise _not_found(ref)
    data = await bot_data["mbc"].fetch_bus_arrivals(transport, str(bus.id))
    arrivals = [
        Arrival(
            line=bus_cache.route_codes.get(route.route_id, route.route_id),
            destination=route.headsign,
            seconds=arrival.seconds,
        )
        for route in data.routes
        for arrival in route.arrivals
    ]
    return _in_line_order(arrivals)


async def _fetch_cercanias(
    bot_data: "BotData",
    ref: StationRef,
) -> tuple[Arrival, ...]:
    """Fetch and normalize the arrivals of a Cercanias station.

    Args:
        bot_data: Application data holding the cache and API clients.
        ref: Reference to the Cercanias station.

    Returns:
        Normalized arrivals ordered by line.

    Raises:
        StopNotFoundError: If the station is not in the cache.
    """
    cerc = bot_data["cache"].cercanias.station_id_map.get(int(ref.station_id))
    if cerc is None:
        raise _not_found(ref)
    data = await bot_data["mbc"].fetch_cercanias_arrivals(str(cerc.id))
    arrivals = [
        Arrival(
            line=train.line,
            destination=train.destination,
            seconds=train.seconds,
            platform=train.platform,
        )
        for train in data.arrivals
    ]
    return _in_line_order(arrivals)


async def _fetch_bici(
    bot_data: "BotData",
    ref: StationRef,
) -> BiciAvailability:
    """Fetch the dock availability of a BiciMAD station.

    Args:
        bot_data: Application data holding the cache and API clients.
        ref: Reference to the BiciMAD station.

    Returns:
        Normalized availability of the station.

    Raises:
        StopNotFoundError: If the station is not in the cache.
    """
    bici = bot_data["cache"].bicimad.station_id_map.get(ref.station_id)
    if bici is None:
        raise _not_found(ref)
    status = await bot_data["bicimad"].fetch_station_status(bici.api_id)
    return BiciAvailability(
        active=bool(status.active),
        bikes=status.dock_bikes,
        docks=status.free_bases,
        total=status.total_bases,
        address=status.address.removesuffix(","),
    )


class ArrivalsService:
    """Serve normalized stop arrivals with a per-stop TTL cache.

    Attributes are private; the service is built once with the bot data
    and shared by the web API handlers.
    """

    def __init__(self, bot_data: "BotData") -> None:
        """Create the service with an empty cache.

        Args:
            bot_data: Application data holding the config, cache and
                API clients.
        """
        self._bot_data = bot_data
        self._cache: dict[_CacheKey, tuple[float, StopArrivals]] = {}
        self._locks: dict[_CacheKey, asyncio.Lock] = {}

    async def get(self, ref: StationRef) -> StopArrivals:
        """Return the arrivals of a stop, using the cache when fresh.

        Concurrent requests for the same stop share a single fetch. Errors
        are not cached and propagate to the caller.

        Args:
            ref: Reference to the stop or station.

        Returns:
            Normalized arrivals snapshot of the stop.
        """
        key: _CacheKey = (ref.transport, ref.station_id)
        ttl = self._bot_data["config"].webapp.arrivals_ttl_seconds
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            cached = self._cache.get(key)
            if cached is not None:
                stored_at, value = cached
                if time.monotonic() - stored_at < ttl:
                    logger.debug("arrivals cache hit")
                    return value
            value = await self._fetch(ref)
            if ttl > 0:
                self._cache[key] = (time.monotonic(), value)
            return value

    async def _fetch(self, ref: StationRef) -> StopArrivals:
        """Fetch the arrivals of a stop from its transport API.

        Args:
            ref: Reference to the stop or station.

        Returns:
            Normalized arrivals snapshot stamped with the fetch time.
        """
        arrivals: tuple[Arrival, ...] = ()
        bici: BiciAvailability | None = None
        match ref.transport:
            case "bicimad":
                bici = await _fetch_bici(self._bot_data, ref)
            case "metro":
                arrivals = await _fetch_metro(self._bot_data, ref)
            case "cercanias":
                arrivals = await _fetch_cercanias(self._bot_data, ref)
            case "emt" | "interurbanos":
                arrivals = await _fetch_bus(self._bot_data, ref, ref.transport)
        return StopArrivals(
            ref=ref,
            arrivals=arrivals,
            bici=bici,
            fetched_at=datetime.now(tz=UTC),
        )
