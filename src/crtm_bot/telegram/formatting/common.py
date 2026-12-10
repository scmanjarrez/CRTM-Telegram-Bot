"""Shared helpers for formatting transport data as Telegram HTML."""

from typing import Final

from crtm_bot.domain.transport import STOP_NOUN, Transport

NO_TIMES: Final[str] = "<b>No hay tiempos disponibles.</b>"
"""Message shown when a stop has no arrival estimates."""

_ARRIVING_MAX_SECONDS: Final[int] = 60
"""Remaining seconds up to which a train is shown as arriving."""

_HOUR_SECONDS: Final[int] = 3600
"""Number of seconds in one hour."""


def format_seconds(seconds: int) -> str:
    """Format a remaining time in seconds for display.

    Times up to one minute are shown as 'Llegando', times up to one hour
    as minutes and longer times as hours and minutes.

    Args:
        seconds: Seconds remaining until the arrival.

    Returns:
        Human readable remaining time.
    """
    if seconds <= _ARRIVING_MAX_SECONDS:
        return "Llegando"
    if seconds <= _HOUR_SECONDS:
        return f"{seconds // 60}min"
    hours, rest = divmod(seconds, _HOUR_SECONDS)
    return f"{hours}:{rest // 60:02}h"


def stop_title(transport: Transport, name: str) -> str:
    """Build the title of a stop for error headers.

    Args:
        transport: Transport network the stop belongs to.
        name: Commercial name of the stop or station.

    Returns:
        Capitalized noun for the transport followed by the bold name.
    """
    noun = STOP_NOUN[transport].capitalize()
    return f"{noun} <b>{name}</b>"


def format_unavailable(title: str, service: str) -> str:
    """Format the message shown when a service request fails.

    Args:
        title: Header line identifying the stop.
        service: Name of the service that failed.

    Returns:
        HTML message with the header and the error notice.
    """
    return (
        f"{title}\n\n"
        f"<b>Debido a un error en el servicio de {service} no es posible "
        f"obtener información en estos momentos.</b>"
    )
