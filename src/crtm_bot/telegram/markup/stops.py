"""Pure builders of the stop inline keyboards.

Covers the arrival-times view of a stop, its favorite variant and the
search suggestions list. No database, network or Telegram update access
happens here.
"""

from collections.abc import Sequence

from telegram import InlineKeyboardMarkup

from crtm_bot.domain.transport import StationRef
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    back_menu_button,
    build_markup,
    make_button,
    update_button,
)


def suggestions_kb(refs: Sequence[StationRef]) -> InlineKeyboardMarkup:
    """Build the keyboard of search suggestions.

    Args:
        refs: Suggested stops, one per row.

    Returns:
        Keyboard with one arrival-times button per suggestion.
    """
    return build_markup(
        [
            [make_button(ref.name, cb.time(ref.transport, ref.station_id))]
            for ref in refs
        ]
    )


def stop_kb(
    ref: StationRef,
    *,
    is_favorite: bool,
    back: Sequence[Button] | None = None,
    refresh: cb.CallbackData | None = None,
) -> InlineKeyboardMarkup:
    """Build the keyboard of an arrival-times view for a stop.

    Args:
        ref: Stop whose arrival times are shown.
        is_favorite: Whether the stop is already in favorites.
        back: Optional navigation buttons shown in a single row.
        refresh: Optional callback for the refresh button. Defaults to
            the plain arrival-times callback of the stop.

    Returns:
        Keyboard with refresh, optional back buttons and, when the stop
        is not a favorite yet, a button to save it.
    """
    if refresh is None:
        refresh = cb.time(ref.transport, ref.station_id)
    rows: list[list[Button]] = [[update_button(refresh)]]
    if back:
        rows.append(list(back))
    if not is_favorite:
        rows.append(
            [
                make_button(
                    "❤️ Guardar en Favoritos ❤️",
                    cb.fav(ref.transport, ref.station_id),
                )
            ]
        )
    return build_markup(rows)


def favorite_stop_kb(ref: StationRef) -> InlineKeyboardMarkup:
    """Build the keyboard of the arrival-times view for a favorite stop.

    Args:
        ref: Favorite stop whose arrival times are shown.

    Returns:
        Keyboard with refresh, navigation, and a button to remove the
        stop from favorites.
    """
    return build_markup(
        [
            [update_button(cb.time_fav(ref.transport, ref.station_id))],
            [
                make_button("« Favoritos", cb.favorites()),
                back_menu_button(),
            ],
            [
                make_button(
                    "💔 Eliminar de Favoritos 💔",
                    cb.unfav(ref.transport, ref.station_id),
                )
            ],
        ]
    )
