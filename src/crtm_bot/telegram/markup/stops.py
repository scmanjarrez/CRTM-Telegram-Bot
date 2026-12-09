"""Pure builders of the stop inline keyboards.

Covers the arrival-times view of a stop, its favorite variant and the
search suggestions list. No database, network or Telegram update access
happens here.
"""

from collections.abc import Sequence
from urllib.parse import quote

from telegram import InlineKeyboardMarkup

from crtm_bot.domain.transport import StationRef
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    app_button,
    back_menu_button,
    build_markup,
    make_button,
    update_button,
)


def _with_app_row(
    markup: InlineKeyboardMarkup,
    app_url: str | None,
    ref: StationRef,
) -> InlineKeyboardMarkup:
    """Append a web app row that opens the stop in the app.

    Args:
        markup: Keyboard built with the callback buttons.
        app_url: Base URL of the Mini App, or None when disabled.
        ref: Stop to open in the app.

    Returns:
        The keyboard with an extra last row holding the 'Ver en la app'
        button, or the same keyboard when there is no URL.
    """
    if app_url is None:
        return markup
    station = quote(ref.station_id, safe="")
    btn = app_button(
        app_url,
        "📱 Ver en la app",
        f"#/parada/{ref.transport}/{station}",
    )
    return InlineKeyboardMarkup([*markup.inline_keyboard, [btn]])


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
    app_url: str | None = None,
    back: Sequence[Button] | None = None,
    refresh: cb.CallbackData | None = None,
) -> InlineKeyboardMarkup:
    """Build the keyboard of an arrival-times view for a stop.

    Args:
        ref: Stop whose arrival times are shown.
        is_favorite: Whether the stop is already in favorites.
        app_url: Base URL of the Mini App, or None to omit its button.
        back: Optional navigation buttons shown in a single row.
        refresh: Optional callback for the refresh button. Defaults to
            the plain arrival-times callback of the stop.

    Returns:
        Keyboard with refresh, optional back buttons, a button to send
        the location of the stop, an optional web app button and, when
        the stop is not a favorite yet, a button to save it as the last
        row.
    """
    if refresh is None:
        refresh = cb.time(ref.transport, ref.station_id)
    rows: list[list[Button]] = [[update_button(refresh)]]
    if back:
        rows.append(list(back))
    rows.append(
        [
            make_button(
                "🗺️ Ubicación",
                cb.venue(ref.transport, ref.station_id),
            )
        ]
    )
    if not is_favorite:
        rows.append(
            [
                make_button(
                    "❤️ Guardar en Favoritos ❤️",
                    cb.fav(ref.transport, ref.station_id),
                )
            ]
        )
    return _with_app_row(build_markup(rows), app_url, ref)


def favorite_stop_kb(
    ref: StationRef,
    *,
    app_url: str | None = None,
) -> InlineKeyboardMarkup:
    """Build the keyboard of the arrival-times view for a favorite stop.

    Args:
        ref: Favorite stop whose arrival times are shown.
        app_url: Base URL of the Mini App, or None to omit its button.

    Returns:
        Keyboard with refresh, navigation (favorites and main menu), a
        button to send the location of the stop, an optional web app
        button and, as the last row, a button to remove the stop from
        favorites.
    """
    markup = build_markup(
        [
            [update_button(cb.time_fav(ref.transport, ref.station_id))],
            [
                make_button("« Favoritos", cb.favorites()),
                back_menu_button(),
            ],
            [
                make_button(
                    "🗺️ Ubicación",
                    cb.venue(ref.transport, ref.station_id),
                )
            ],
            [
                make_button(
                    "💔 Eliminar de Favoritos 💔",
                    cb.unfav(ref.transport, ref.station_id),
                )
            ],
        ]
    )
    return _with_app_row(markup, app_url, ref)
