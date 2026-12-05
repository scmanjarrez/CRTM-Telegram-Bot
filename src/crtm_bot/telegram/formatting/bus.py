"""Format bus stop arrival times as Telegram HTML."""

from collections.abc import Mapping

from crtm_bot.apis.mbc.arrival_schemas import BusTimesResponse
from crtm_bot.domain.line_order import bus_line_key
from crtm_bot.telegram.formatting.common import (
    NO_TIMES,
    format_seconds,
)


def format_bus(
    name: str,
    station_id: str,
    data: BusTimesResponse,
    route_codes: Mapping[str, str],
) -> str:
    """Format the arrival times of a bus stop for Telegram.

    Args:
        name: Display name of the stop.
        station_id: Identifier of the stop shown in the header.
        data: Arrival estimates for the stop.
        route_codes: Mapping from route identifier to displayed line code.

    Returns:
        HTML message with the arrival times grouped by route.
    """
    lines = [f"Tiempos en parada <b>{name} ({station_id})</b>", ""]
    if not data.routes:
        return "\n".join([*lines, NO_TIMES])

    def line_of(route_id: str) -> str:
        """Return the displayed line code of a route.

        Args:
            route_id: Route identifier returned by the API.

        Returns:
            Line code, or the route identifier when it is unknown.
        """
        return route_codes.get(route_id, route_id)

    routes = sorted(
        data.routes,
        key=lambda r: bus_line_key(line_of(r.route_id)),
    )
    for route in routes:
        times = ", ".join(format_seconds(a.seconds) for a in route.arrivals)
        lines.append(f"<b>Línea {line_of(route.route_id)}:</b>")
        lines.append(f"- Destino: <code>{route.headsign}</code>")
        lines.append(f"- Tiempo(s): <code>{times}</code>")
        lines.append("")
    return "\n".join(lines)
