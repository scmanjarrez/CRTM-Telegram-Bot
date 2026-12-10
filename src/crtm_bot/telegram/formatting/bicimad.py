"""Format BiciMAD station status as Telegram HTML."""

from collections.abc import Mapping
from typing import Final

from crtm_bot.apis.bicimad.schemas import BiciMadStationElement

_OCCUP: Final[Mapping[int, str]] = {
    0: "Baja",
    1: "Media",
    2: "Alta",
    3: "No disponible",
}
"""Occupancy label for each BiciMAD 'light' status code."""


def format_bici(name: str, data: BiciMadStationElement) -> str:
    """Format the status of a BiciMAD station for Telegram.

    Args:
        name: Display name of the station.
        data: Real-time data of the station.

    Returns:
        HTML message with the station status and availability.
    """
    state = "activa" if data.active else "inactiva"
    address = data.address.removesuffix(",")
    occupation = _OCCUP.get(data.light, _OCCUP[3])
    total = data.total_bases
    lines = [
        f"Estadísticas de estación <b>{name}</b>",
        "",
        f"- <b>Estado</b>: <code>{state}</code>",
        f"- <b>Dirección</b>: <code>{address}</code>",
        f"- <b>Nivel ocupación</b>: <code>{occupation}</code>",
        f"- <b>Bicis</b>: <code>{data.dock_bikes}/{total}</code>",
        f"- <b>Anclajes</b>: <code>{data.free_bases}/{total}</code>",
        (
            f"- <b>Anclajes reservados</b>: "
            f"<code>{data.reservations_count}/{total}</code>"
        ),
    ]
    return "\n".join(lines)
