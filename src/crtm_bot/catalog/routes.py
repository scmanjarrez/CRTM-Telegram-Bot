"""Bus line lookup by public code and callback-safe route keys.

Pure lookup helpers over the in-memory bus caches. No I/O.
"""

from collections.abc import Callable

from crtm_bot.domain.cache import AppCache, BusCache
from crtm_bot.domain.routes import BusRoute
from crtm_bot.domain.transport import BUS_TYPES

BusTransport = BUS_TYPES
"""Bus network identifier: 'emt' or 'interurbanos'."""


def _bus_sources(
    cache: AppCache,
) -> tuple[tuple[BusTransport, BusCache], ...]:
    """Return the bus caches in lookup order, EMT first.

    Args:
        cache: Application cache holding the bus caches.

    Returns:
        Pairs of transport identifier and its bus cache.
    """
    return (("emt", cache.emt), ("interurbanos", cache.interurbanos))


def _strip_zeros(code: str) -> str:
    """Normalize a line code by dropping leading zeros.

    Args:
        code: Public line code, for example '027'.

    Returns:
        The lowercase code without leading zeros, or '0' if empty.
    """
    return code.casefold().lstrip("0") or "0"


def _select_routes(
    cache: AppCache,
    matches: Callable[[BusRoute], bool],
) -> list[tuple[BusTransport, BusRoute]]:
    """Collect the bus routes accepted by a predicate.

    Args:
        cache: Application cache holding the bus caches.
        matches: Predicate deciding whether a route is returned.

    Returns:
        Matching routes, EMT first, sorted by code and route id.
    """
    found: list[tuple[BusTransport, BusRoute]] = []
    for transport, bus_cache in _bus_sources(cache):
        routes = sorted(
            bus_cache.routes.values(),
            key=lambda route: (route.code, route.route_id),
        )
        found.extend((transport, route) for route in routes if matches(route))
    return found


def find_routes(
    cache: AppCache,
    code: str,
) -> list[tuple[BusTransport, BusRoute]]:
    """Find the bus lines matching a public line code.

    Tries an exact case-insensitive match first, in EMT and then in
    interurban lines. If nothing matches, retries ignoring leading zeros
    on both sides, so '27' finds '027'. Several lines may match.

    Args:
        cache: Application cache holding the bus caches.
        code: Line code typed by the user, for example '27'.

    Returns:
        Matching pairs of transport and route, EMT first.
    """
    wanted = code.casefold()
    exact = _select_routes(
        cache,
        lambda route: route.code.casefold() == wanted,
    )
    if exact:
        return exact

    wanted_digits = _strip_zeros(code)
    return _select_routes(
        cache,
        lambda route: _strip_zeros(route.code) == wanted_digits,
    )


def get_route(
    cache: AppCache,
    transport: BusTransport,
    route_id: str,
) -> BusRoute | None:
    """Return the bus route with the given API identifier.

    Args:
        cache: Application cache holding the bus caches.
        transport: Bus network the route belongs to.
        route_id: API route identifier, the internal key.

    Returns:
        The matching route, or None if it does not exist.
    """
    bus_cache = cache.emt if transport == "emt" else cache.interurbanos
    return bus_cache.routes.get(route_id)


def encode_route_key(route_id: str) -> str:
    """Encode an API route identifier for use in callback data.

    Replaces underscores with dots, since underscores are not safe in
    the callback payload format used by the bot.

    Args:
        route_id: API route identifier, for example 'CRTM_9__PI2__065_'.

    Returns:
        The encoded key, reversible with decode_route_key.
    """
    return route_id.replace("_", ".")


def decode_route_key(key: str) -> str:
    """Decode a callback route key back to the API route identifier.

    Args:
        key: Key produced by encode_route_key.

    Returns:
        The original API route identifier.
    """
    return key.replace(".", "_")
