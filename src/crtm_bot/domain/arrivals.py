"""Normalized models for stop arrivals and bike availability.

Pure data definitions with no I/O. Values are produced by the catalog
and transport layers and consumed by the Telegram views.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from crtm_bot.domain.transport import StationRef


class Arrival(BaseModel, frozen=True):
    """Single upcoming arrival at a stop.

    Attributes:
        line: Line code shown to the user.
        destination: Destination label of the service.
        seconds: Seconds until arrival, or None when no estimate exists.
        platform: Platform or track identifier, when known.
        realtime: Whether the estimate comes from real-time data.
    """

    line: str = Field(description="Line code shown to the user.")
    destination: str = Field(description="Destination label of the service.")
    seconds: int | None = Field(
        description="Seconds until arrival, or None when no estimate exists.",
    )
    platform: str | None = Field(
        default=None,
        description="Platform or track identifier, when known.",
    )
    realtime: bool = Field(
        default=True,
        description="Whether the estimate comes from real-time data.",
    )


class BiciAvailability(BaseModel, frozen=True):
    """Bike-sharing dock availability near a stop.

    Attributes:
        active: Whether the bike station is currently in service.
        bikes: Number of bikes available.
        docks: Number of free docks available.
        total: Total number of bases in the station.
        address: Human-readable station address.
    """

    active: bool = Field(description="Whether the station is in service.")
    bikes: int = Field(description="Number of bikes available.")
    docks: int = Field(description="Number of free docks available.")
    total: int = Field(description="Total number of bases in the station.")
    address: str = Field(description="Human-readable station address.")


class StopArrivals(BaseModel, frozen=True):
    """Arrivals snapshot for a single stop.

    Attributes:
        ref: Reference to the stop the arrivals belong to.
        arrivals: Upcoming arrivals at the stop, in display order.
        bici: Bike availability near the stop, when available.
        fetched_at: Timezone-aware UTC instant the data was fetched.
    """

    ref: StationRef = Field(description="Reference to the stop.")
    arrivals: tuple[Arrival, ...] = Field(
        default=(),
        description="Upcoming arrivals at the stop, in display order.",
    )
    bici: BiciAvailability | None = Field(
        default=None,
        description="Bike availability near the stop, when available.",
    )
    fetched_at: datetime = Field(
        description="Timezone-aware UTC instant the data was fetched.",
    )
