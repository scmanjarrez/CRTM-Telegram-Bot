"""Format bus line and route views as Telegram HTML.

Pure text builders for the route lookup. No I/O happens here.
"""

from collections.abc import Sequence
from html import escape
from typing import Final

from crtm_bot.catalog.routes import BusTransport
from crtm_bot.domain.routes import BusRoute, BusVariant
from crtm_bot.domain.stations import BusStation
from crtm_bot.domain.transport import TRANSPORT_LABEL

MAX_TEXT: Final[int] = 3800
"""Maximum length of a route stops message before it is cut."""

_ELLIPSIS: Final[str] = "…"
"""Marker appended when the stops list is cut."""


def _route_title(transport: BusTransport, route: BusRoute) -> str:
    """Build the bold title line shared by the route views.

    Args:
        transport: Bus network the route belongs to.
        route: Bus route shown in the title.

    Returns:
        Escaped HTML with the transport label, code and route name.
    """
    label = escape(TRANSPORT_LABEL[transport])
    return f"<b>{label} {escape(route.code)}</b> · {escape(route.name)}"


def _fit_lines(head: str, lines: Sequence[str]) -> str:
    """Join the header and as many lines as fit in MAX_TEXT.

    Args:
        head: Text placed before the lines, kept whole.
        lines: Body lines in display order.

    Returns:
        The full text if it fits, otherwise the leading lines followed
        by an ellipsis on its own line.
    """
    text = head + "\n".join(lines)
    if len(text) <= MAX_TEXT:
        return text
    kept: list[str] = []
    for line in lines:
        candidate = head + "\n".join([*kept, line, _ELLIPSIS])
        if len(candidate) > MAX_TEXT:
            break
        kept.append(line)
    return head + "\n".join([*kept, _ELLIPSIS])


def format_route_header(
    transport: BusTransport,
    route: BusRoute,
) -> str:
    """Build the header asking the user to pick a direction.

    Args:
        transport: Bus network the route belongs to.
        route: Bus route to describe.

    Returns:
        HTML text with the route title and the direction prompt.
    """
    return f"{_route_title(transport, route)}\nElige un sentido:"


def format_route_stops(
    transport: BusTransport,
    route: BusRoute,
    variant: BusVariant,
    stops: Sequence[BusStation],
) -> str:
    """Build the numbered list of stops of a route variant.

    Numbers run over all stops of the variant, not only the visible
    page. The list is cut at MAX_TEXT, keeping whole lines.

    Args:
        transport: Bus network the route belongs to.
        route: Bus route the variant belongs to.
        variant: Variant whose direction is shown.
        stops: Stops of the variant in travel order.

    Returns:
        HTML text with the route title, the headsign and the stops.
    """
    head = (
        f"{_route_title(transport, route)}\n"
        f"Hacia <b>{escape(variant.headsign)}</b>\n\n"
    )
    lines = [
        f"{number}. {escape(stop.name)} ({stop.id})"
        for number, stop in enumerate(stops, start=1)
    ]
    return _fit_lines(head, lines)


def format_routes_not_found() -> str:
    """Build the message shown when no line matches the code.

    Returns:
        HTML text saying the line was not found.
    """
    return "Línea no encontrada"


def format_route_unavailable() -> str:
    """Build the message shown when a route or variant no longer exists.

    Returns:
        HTML text asking the user to search the line again.
    """
    return "Ruta no disponible, vuelve a buscarla"


def format_routes_usage() -> str:
    """Build the usage message of the line command.

    Returns:
        HTML text showing how to call the line command.
    """
    return "Uso: <code>/linea &lt;código&gt;</code>"
