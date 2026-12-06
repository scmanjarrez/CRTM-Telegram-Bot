"""Pure builders of the nearby stops keyboards and location request.

No database, network or Telegram update access happens here.
"""

from collections.abc import Sequence
from typing import Final, Literal

from telegram import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from crtm_bot.catalog.nearby import NearbyStop
from crtm_bot.domain.transport import TRANSPORT_EMOJI, Transport
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    build_markup,
    chunk,
    make_button,
)

RADII: Final[tuple[int, ...]] = (300, 500, 1000)
"""Search radii offered to the user, in meters."""

_FILTERS: Final[tuple[tuple[Transport | Literal["all"], str], ...]] = (
    ("all", "Todo"),
    ("metro", "🚇"),
    ("cercanias", "🚆"),
    ("emt", "🚌 EMT"),
    ("interurbanos", "🚍 Interurb."),
    ("bicimad", "🚲"),
)
"""Transport filters offered to the user, with their button labels."""

_ACTIVE_MARK: Final[str] = "•"
"""Prefix marking the active filter or radius."""


def ask_location_kb() -> ReplyKeyboardMarkup:
    """Build the one-time keyboard that requests the user location.

    Returns:
        Reply keyboard with a single button that sends the location.
    """
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📍 Enviar mi ubicación", request_location=True)]],
        one_time_keyboard=True,
        resize_keyboard=True,
    )


def _mark(label: str, *, active: bool) -> str:
    """Prefix a label with the active mark when it is selected.

    Args:
        label: Button label to display.
        active: Whether the option is the current selection.

    Returns:
        The label, prefixed with the active mark when selected.
    """
    return f"{_ACTIVE_MARK} {label}" if active else label


def _stop_rows(stops: Sequence[NearbyStop]) -> list[Sequence[Button]]:
    """Build one row per stop with a button to its arrival times.

    Args:
        stops: Stops found within the search radius.

    Returns:
        One single-button row per stop, in the given order.
    """
    return [
        [
            make_button(
                f"{TRANSPORT_EMOJI[stop.ref.transport]} {stop.ref.name}",
                cb.time(stop.ref.transport, stop.ref.station_id),
            )
        ]
        for stop in stops
    ]


def _filter_rows(
    lat: float,
    lon: float,
    transport_filter: Transport | Literal["all"],
    radius_m: int,
) -> list[Sequence[Button]]:
    """Build the transport filter rows, at most four buttons per row.

    Args:
        lat: Latitude of the search center.
        lon: Longitude of the search center.
        transport_filter: Currently selected transport filter.
        radius_m: Currently selected search radius in meters.

    Returns:
        Filter button rows with the selected filter marked.
    """
    buttons = [
        make_button(
            _mark(label, active=key == transport_filter),
            cb.nearby(lat, lon, key, radius_m),
        )
        for key, label in _FILTERS
    ]
    return [list(row) for row in chunk(buttons)]


def _radius_row(
    lat: float,
    lon: float,
    transport_filter: Transport | Literal["all"],
    radius_m: int,
) -> list[Sequence[Button]]:
    """Build the search radius row.

    Args:
        lat: Latitude of the search center.
        lon: Longitude of the search center.
        transport_filter: Currently selected transport filter.
        radius_m: Currently selected search radius in meters.

    Returns:
        A single row with one button per radius, the selected one marked.
    """
    return [
        [
            make_button(
                _mark(f"{radius} m", active=radius == radius_m),
                cb.nearby(lat, lon, transport_filter, radius),
            )
            for radius in RADII
        ]
    ]


def nearby_kb(
    stops: Sequence[NearbyStop],
    lat: float,
    lon: float,
    transport_filter: Transport | Literal["all"],
    radius_m: int,
) -> InlineKeyboardMarkup:
    """Build the keyboard of the nearby stops search result.

    Args:
        stops: Stops found within the search radius.
        lat: Latitude of the search center.
        lon: Longitude of the search center.
        transport_filter: Currently selected transport filter.
        radius_m: Currently selected search radius in meters.

    Returns:
        Keyboard with one button per stop, the transport filters and the
        radius selector.
    """
    rows: list[Sequence[Button]] = [
        *_stop_rows(stops),
        *_filter_rows(lat, lon, transport_filter, radius_m),
        *_radius_row(lat, lon, transport_filter, radius_m),
    ]
    return build_markup(rows)
