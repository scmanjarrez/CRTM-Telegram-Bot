"""Pure builders of the favorites inline keyboards.

Covers the favorites list and the selector used to rename a favorite.
No database, network or Telegram update access happens here.
"""

from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType

from telegram import InlineKeyboardMarkup

from crtm_bot.domain.transport import StationRef, Transport
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    back_menu_button,
    build_markup,
    make_button,
)

_LABEL_PREFIX: Mapping[Transport, str] = MappingProxyType(
    {
        "bicimad": "bicimad",
        "metro": "metro",
        "cercanias": "cerc",
        "emt": "emt",
        "interurbanos": "urb",
    }
)
"""Short transport name shown before the alias of each favorite."""


def _alias_rows(
    items: Sequence[tuple[StationRef, str]],
    make: Callable[[Transport, str], cb.CallbackData],
) -> list[list[Button]]:
    """Build one row per favorite, labelled with its transport and alias.

    Args:
        items: Pairs of stop reference and alias shown as label.
        make: Callback factory receiving the transport and station id.

    Returns:
        One single-button row for each item, in the same order.
    """
    return [
        [
            make_button(
                f"{_LABEL_PREFIX[ref.transport]}: {alias}",
                make(ref.transport, ref.station_id),
            )
        ]
        for ref, alias in items
    ]


def favorites_kb(
    items: Sequence[tuple[StationRef, str]],
) -> InlineKeyboardMarkup:
    """Build the favorites list keyboard.

    Args:
        items: Pairs of favorite stop and alias, shown one per row.

    Returns:
        Keyboard with one button per favorite and the main menu button.
    """
    rows = _alias_rows(items, cb.time_fav)
    rows.append([back_menu_button()])
    return build_markup(rows)


def rename_kb(items: Sequence[tuple[StationRef, str]]) -> InlineKeyboardMarkup:
    """Build the keyboard that selects a favorite to rename.

    Args:
        items: Pairs of favorite stop and alias, shown one per row.

    Returns:
        Keyboard with one rename button per favorite and the main menu
        button.
    """
    rows = _alias_rows(items, cb.rename_fav)
    rows.append([back_menu_button()])
    return build_markup(rows)
