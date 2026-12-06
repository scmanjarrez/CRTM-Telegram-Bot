"""Build the inline keyboards of the bus route lookup.

Covers the route choice list, the direction list and the paginated
stops of a route variant. No database, network or Telegram update
access happens here.
"""

import math
from collections.abc import Sequence
from typing import Final

from telegram import InlineKeyboardMarkup

from crtm_bot.catalog.routes import BusTransport, encode_route_key
from crtm_bot.domain.routes import BusRoute
from crtm_bot.domain.stations import BusStation
from crtm_bot.domain.transport import TRANSPORT_LABEL
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    build_markup,
    make_button,
)

PAGE_SIZE: Final[int] = 8
"""Number of stops shown on each page of a route variant."""

_PREV_LABEL: Final[str] = "\N{SINGLE LEFT-POINTING ANGLE QUOTATION MARK}"
"""Label of the button that goes to the previous page."""
_NEXT_LABEL: Final[str] = "\N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK}"
"""Label of the button that goes to the next page."""


def routes_choice_kb(
    matches: Sequence[tuple[BusTransport, BusRoute]],
) -> InlineKeyboardMarkup:
    """Build the keyboard to choose among several matching lines.

    Args:
        matches: Pairs of transport and route found for the code.

    Returns:
        Keyboard with one button per route.
    """
    rows: list[list[Button]] = [
        [
            make_button(
                f"{TRANSPORT_LABEL[transport]} {route.code} · {route.name}",
                cb.route(transport, encode_route_key(route.route_id)),
            )
        ]
        for transport, route in matches
    ]
    return build_markup(rows)


def route_variants_kb(
    transport: BusTransport,
    route: BusRoute,
) -> InlineKeyboardMarkup:
    """Build the keyboard to choose the direction of a route.

    Args:
        transport: Bus network the route belongs to.
        route: Bus route whose variants are listed.

    Returns:
        Keyboard with one button per variant.
    """
    key = encode_route_key(route.route_id)
    rows: list[list[Button]] = [
        [
            make_button(
                f"➡️ {variant.headsign}",
                cb.route_stops(transport, key, idx, 0),
            )
        ]
        for idx, variant in enumerate(route.variants)
    ]
    return build_markup(rows)


def route_stops_kb(
    transport: BusTransport,
    route: BusRoute,
    variant_idx: int,
    page: int,
    stops: Sequence[BusStation],
) -> InlineKeyboardMarkup:
    """Build the keyboard of one page of stops of a route variant.

    The page is clamped to the existing range. Stop buttons open the
    arrival times of the stop. Navigation buttons are added only when
    the neighbour page exists, and the direction button only when the
    route has more than one variant.

    Args:
        transport: Bus network the route belongs to.
        route: Bus route the variant belongs to.
        variant_idx: Index of the variant being shown.
        page: Requested page number, starting at 0.
        stops: Stops of the variant in travel order.

    Returns:
        Keyboard with the page stops, page navigation and the other
        direction.
    """
    key = encode_route_key(route.route_id)
    total_pages = math.ceil(len(stops) / PAGE_SIZE)
    page = min(max(page, 0), max(total_pages - 1, 0))
    start = page * PAGE_SIZE
    page_stops = stops[start : start + PAGE_SIZE]

    rows: list[list[Button]] = [
        [
            make_button(
                f"{start + offset}. {stop.name}",
                cb.time(transport, str(stop.id)),
            )
        ]
        for offset, stop in enumerate(page_stops, start=1)
    ]

    nav: list[Button] = []
    if page > 0:
        nav.append(
            make_button(
                _PREV_LABEL,
                cb.route_stops(transport, key, variant_idx, page - 1),
            )
        )
    if page < total_pages - 1:
        nav.append(
            make_button(
                _NEXT_LABEL,
                cb.route_stops(transport, key, variant_idx, page + 1),
            )
        )
    if nav:
        rows.append(nav)

    if len(route.variants) > 1:
        other = (variant_idx + 1) % len(route.variants)
        rows.append(
            [
                make_button(
                    "⇄ Otro sentido",
                    cb.route_stops(transport, key, other, 0),
                )
            ]
        )
    return build_markup(rows)
