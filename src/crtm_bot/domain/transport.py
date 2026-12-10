"""Transport networks, labels, command mappings and parsing.

Pure domain constants and the transport-agnostic stop reference. No I/O.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel, Field

Transport = Literal["bicimad", "metro", "cercanias", "emt", "interurbanos"]
"""Identifier of a supported transport network.

'bicimad' for BiciMAD bikes, 'metro' for Metro, 'cercanias' for
Cercanias, 'emt' for EMT buses, 'interurbanos' for interurban buses.
"""

TRANSPORTS: tuple[Transport, ...] = (
    "bicimad",
    "metro",
    "cercanias",
    "emt",
    "interurbanos",
)
"""All supported transport identifiers, in display order."""


def parse_transport(raw: str) -> Transport | None:
    """Return the transport matching a raw identifier, or None.

    Narrows an untrusted string, such as a callback argument, to a known
    transport identifier without raising on unsupported values.

    Args:
        raw: Transport identifier received from an external source.

    Returns:
        The matching transport, or None if it is not supported.
    """
    for transport in TRANSPORTS:
        if raw == transport:
            return transport
    return None


BUS_TYPES = Literal["emt", "interurbanos"]
"""Type of bus transport.

'emt' for EMT buses, 'interurbanos' for interurban buses."""

COMMAND_TRANSPORT: Mapping[str, Transport] = MappingProxyType(
    {
        "bici": "bicimad",
        "metro": "metro",
        "cercanias": "cercanias",
        "emt": "emt",
        "interurbano": "interurbanos",
    }
)
"""Mapping from bot command name (without slash) to transport."""

STOP_NOUN: Mapping[Transport, str] = MappingProxyType(
    {
        "bicimad": "estación",
        "metro": "estación",
        "cercanias": "estación",
        "emt": "parada",
        "interurbanos": "parada",
    }
)
"""Noun used to name a stop of each transport in user messages."""

LOGO_FILE: Mapping[Transport, str] = MappingProxyType(
    {
        "bicimad": "bici",
        "metro": "metro",
        "cercanias": "cerc",
        "emt": "emt",
        "interurbanos": "urb",
    }
)
"""Logo file base name of each transport."""

TRANSPORT_LABEL: Mapping[Transport, str] = MappingProxyType(
    {
        "bicimad": "BiciMAD",
        "metro": "Metro",
        "cercanias": "Cercanías",
        "emt": "EMT",
        "interurbanos": "Interurbano",
    }
)
"""Human-readable label of each transport."""

TRANSPORT_EMOJI: Mapping[Transport, str] = MappingProxyType(
    {
        "bicimad": "🚲",
        "metro": "🚇",
        "cercanias": "🚆",
        "emt": "🚌",
        "interurbanos": "🚍",
    }
)
"""Emoji representing each transport."""


class StationRef(BaseModel, frozen=True):
    """Transport-agnostic reference to a stop or station.

    Attributes:
        transport: Transport network the stop belongs to.
        station_id: Stop identity; BiciMAD number or stringified id.
        name: Human-readable stop name.
    """

    transport: Transport = Field(description="Transport network of the stop.")
    station_id: str = Field(
        description="Stop identity: BiciMAD number or stringified id."
    )
    name: str = Field(description="Human-readable stop name.")
