"""Inline mode handlers: search stops and edit inline arrival messages."""

from contextlib import suppress
from typing import Final

import telegram.error
from telegram import (
    InlineQueryResultArticle,
    InputTextMessageContent,
    Update,
)
from telegram.constants import ParseMode

from crtm_bot.catalog import search
from crtm_bot.domain.transport import (
    COMMAND_TRANSPORT,
    LOGO_FILE,
    STOP_NOUN,
    StationRef,
    Transport,
    parse_transport,
)
from crtm_bot.telegram import arrival_texts, replies
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.markup import stops as stops_kb

LOGOS_URL: Final = (
    "https://raw.githubusercontent.com/"
    "scmanjarrez/CRTM-Telegram-Bot/master/logos"
)
"""Base URL of the transport logo images used as inline thumbnails."""

_NUMBERED: Final[tuple[Transport, ...]] = (
    "bicimad",
    "emt",
    "interurbanos",
)
"""Transports whose stops can be looked up by their public number."""

_MAX_RESULTS: Final[int] = 50
"""Maximum number of inline results sent back to Telegram."""

_TIME_ARGS: Final[int] = 2
"""Number of arguments of an arrival times callback."""

_MIN_QUERY_ARGS: Final[int] = 2
"""Minimum number of words of an inline query: command and search."""

_THUMB_SIZE: Final[int] = 48
"""Width and height in pixels of the inline result thumbnails."""


async def edit_text(
    update: Update,
    context: CustomContext,
    message_id: str,
    callback_data: str,
) -> None:
    """Refresh the arrival times of an inline message.

    Ignores callbacks that are not arrival-times requests. The edit
    error raised when the text did not change is suppressed.

    Args:
        update: Update that triggered the refresh.
        context: Telegram context holding the bot data.
        message_id: Identifier of the inline message to edit.
        callback_data: Encoded callback string of the arrival times.
    """
    try:
        data = cb.CallbackData.parse(callback_data)
    except ValueError:
        return
    if data.action != cb.Action.TIME or len(data.args) != _TIME_ARGS:
        return

    transport = parse_transport(data.args[0])
    if transport is None:
        return
    ref = search.get_station(
        context.bot_data["cache"], transport, data.args[1]
    )
    if ref is None:
        return

    await replies.answer(update)
    text = await arrival_texts.stop_text(context, ref)
    markup = stops_kb.stop_kb(ref, is_favorite=True)
    with suppress(telegram.error.BadRequest):
        _ = await context.bot.edit_message_text(
            text,
            inline_message_id=message_id,
            parse_mode=ParseMode.HTML,
            reply_markup=markup,
        )


async def inline_message(update: Update, context: CustomContext) -> None:
    """Handle the choice of an inline result.

    Args:
        update: Update carrying the chosen inline result.
        context: Telegram context holding the bot data.
    """
    chosen = update.chosen_inline_result
    if chosen is not None and chosen.inline_message_id is not None:
        await edit_text(
            update, context, chosen.inline_message_id, chosen.result_id
        )


async def inline_query(update: Update, context: CustomContext) -> None:
    """Answer an inline query with the stops matching the search.

    The query must be a transport command followed by a number or by
    the words of a stop name.

    Args:
        update: Update carrying the inline query.
        context: Telegram context holding the bot data and cache.
    """
    query = update.inline_query
    if query is None or query.query == "":
        return

    args = query.query.split()
    if len(args) < _MIN_QUERY_ARGS:
        return
    transport = COMMAND_TRANSPORT.get(search.normalize(args[0]).lower())
    if transport is None:
        return

    cache = context.bot_data["cache"]
    if args[1].isdecimal() and transport in _NUMBERED:
        ref = search.find_stop_by_number(cache, transport, args[1])
        refs = [] if ref is None else [ref]
    else:
        refs = search.search_stations(cache, transport, args[1:])

    results = [_result(ref, transport) for ref in refs]
    _ = await query.answer(results[:_MAX_RESULTS])


def _result(ref: StationRef, transport: Transport) -> InlineQueryResultArticle:
    """Build the inline result that opens the arrival times of a stop.

    Args:
        ref: Stop offered as result.
        transport: Transport network of the stop.

    Returns:
        Article result whose id is the encoded arrival times callback.
    """
    if transport == "bicimad":
        msg = f"estadísticas de {STOP_NOUN[transport]}"
    else:
        msg = f"tiempos en {STOP_NOUN[transport]}"
    return InlineQueryResultArticle(
        id=cb.time(transport, ref.station_id).encode(),
        title=f"{msg} {ref.name}",
        input_message_content=InputTextMessageContent(
            f"Recopilando {msg} <b>{ref.name}</b>",
            parse_mode=ParseMode.HTML,
        ),
        reply_markup=stops_kb.stop_kb(ref, is_favorite=True),
        thumbnail_url=(f"{LOGOS_URL}/{LOGO_FILE[transport]}.png"),
        thumbnail_height=_THUMB_SIZE,
        thumbnail_width=_THUMB_SIZE,
    )
