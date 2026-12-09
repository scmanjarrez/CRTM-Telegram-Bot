"""Pure builders of the navigation inline keyboards.

Covers the main menu, the weather view and the transport browsing flow
(lines, initials and stations). No database, network or Telegram update
access happens here.
"""

from collections.abc import Sequence

from telegram import InlineKeyboardMarkup

from crtm_bot.domain.transport import StationRef, Transport
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import (
    Button,
    app_button,
    back_menu_button,
    build_markup,
    chunk,
    make_button,
    update_button,
)


def _grid(buttons: Sequence[Button]) -> list[list[Button]]:
    """Arrange buttons in rows of at most KB_MAX_WIDTH.

    Args:
        buttons: Buttons to arrange.

    Returns:
        Rows of buttons preserving the original order.
    """
    return [list(row) for row in chunk(buttons)]


def main_menu(app_url: str | None = None) -> InlineKeyboardMarkup:
    """Build the main menu keyboard.

    Args:
        app_url: Base URL of the Mini App, or None when it is disabled.

    Returns:
        Keyboard with the weather, transport and favorites entries, plus
        an 'Abrir app' row when the Mini App is enabled.
    """
    markup = build_markup(
        [
            [
                make_button("🌤 Tiempo 🌤", cb.weather()),
                make_button("🚲 bicimad 🚲", cb.bus("bicimad")),
            ],
            [
                make_button("🚇 Metro 🚇", cb.train("metro")),
                make_button("🚆 Cercanías 🚆", cb.train("cercanias")),
            ],
            [
                make_button("🚎 EMT 🚎", cb.bus("emt")),
                make_button("🚌 Interurbano 🚌", cb.bus("interurbanos")),
            ],
            [make_button("❤️ Favoritos ❤️", cb.favorites())],
        ]
    )
    if app_url is None:
        return markup
    return InlineKeyboardMarkup(
        [
            *markup.inline_keyboard,
            (app_button(app_url, "📱 Abrir app"),),
        ]
    )


def weather_kb() -> InlineKeyboardMarkup:
    """Build the weather view keyboard.

    Returns:
        Keyboard with a refresh button and the main menu button.
    """
    return build_markup([[update_button(cb.weather())], [back_menu_button()]])


def lines_kb(
    transport: Transport, lines: Sequence[str]
) -> InlineKeyboardMarkup:
    """Build the line selection keyboard of a transport.

    Args:
        transport: Transport network whose lines are listed.
        lines: Line identifiers to show as buttons.

    Returns:
        Keyboard with the lines, an 'A-Z' button and the main menu button.
    """
    rows = _grid(
        [make_button(name, cb.line(transport, name)) for name in lines]
    )
    rows.append([make_button("A-Z", cb.line(transport, cb.ALL_LINES))])
    rows.append([back_menu_button()])
    return build_markup(rows)


def initials_kb(
    transport: Transport,
    line: str,
    initials: Sequence[str],
) -> InlineKeyboardMarkup:
    """Build the initial letter selection keyboard of a line.

    Args:
        transport: Transport network of the line.
        line: Line identifier, or ALL_LINES for the A-Z listing.
        initials: Initial letters to show as buttons.

    Returns:
        Keyboard with the initials and a back button to the lines menu,
        or to the main menu when the line is ALL_LINES.
    """
    rows = _grid(
        [
            make_button(ini, cb.stations(transport, line, ini))
            for ini in initials
        ]
    )
    if line == cb.ALL_LINES:
        rows.append([back_menu_button()])
    else:
        rows.append([make_button("« Líneas", cb.train(transport))])
    return build_markup(rows)


def stations_kb(
    transport: Transport,
    line: str,
    refs: Sequence[StationRef],
    *,
    initial: str,
) -> InlineKeyboardMarkup:
    """Build the station selection keyboard of a line and initial.

    Args:
        transport: Transport network of the stations.
        line: Line identifier, or ALL_LINES for the A-Z listing.
        refs: Stations to show, one per row.
        initial: Initial letter used to filter the stations, or ALL_LINES.

    Returns:
        Keyboard with one row per station and a back button to the
        initials of the line.
    """
    rows: list[list[Button]] = [
        [
            make_button(
                ref.name,
                cb.time_train(transport, line, initial, ref.station_id),
            )
        ]
        for ref in refs
    ]
    rows.append([make_button("« Letras", cb.line(transport, line))])
    return build_markup(rows)


def back_menu_kb() -> InlineKeyboardMarkup:
    """Build a keyboard with only the main menu button.

    Returns:
        Keyboard with the '« Menú' button.
    """
    return build_markup([[back_menu_button()]])
