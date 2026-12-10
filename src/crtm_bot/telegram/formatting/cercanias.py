"""Format Cercanias arrival times as Telegram HTML."""

from crtm_bot.apis.mbc.arrival_schemas import (
    CercaniasArrival,
    CercaniasTimesResponse,
)
from crtm_bot.domain.line_order import bus_line_key
from crtm_bot.telegram.formatting.common import NO_TIMES, format_seconds


def format_cercanias(name: str, data: CercaniasTimesResponse) -> str:
    """Format the arrival times of a Cercanias station for Telegram.

    Groups the trains by line and destination, showing the platform and
    the remaining time of each train.

    Args:
        name: Display name of the station.
        data: Arrival estimates for the station.

    Returns:
        HTML message with the arrival times grouped by line.
    """
    lines = [f"Tiempos en estación <b>{name}</b>", ""]
    if not data.arrivals:
        return "\n".join([*lines, NO_TIMES])
    grouped: dict[str, dict[str, list[CercaniasArrival]]] = {}
    for arrival in data.arrivals:
        destinations = grouped.setdefault(arrival.line, {})
        destinations.setdefault(arrival.destination, []).append(arrival)
    for line in sorted(grouped, key=bus_line_key):
        lines.append(f"<b>Línea {line}:</b>")
        for destination, arrivals in grouped[line].items():
            times = ", ".join(format_seconds(a.seconds) for a in arrivals)
            platform = arrivals[0].platform
            lines.append(
                f"- Destino: <code>{destination} (Vía {platform})</code>"
            )
            lines.append(f"- Tiempo(s): <code>{times}</code>")
            lines.append("")
    return "\n".join(lines)
