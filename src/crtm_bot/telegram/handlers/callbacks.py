"""Dispatcher of the inline keyboard callbacks to the bot views."""

import logging

from telegram import Update

from crtm_bot.domain.transport import parse_transport
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram import identity, replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import inline
from crtm_bot.telegram.views import menus, stops

logger = logging.getLogger(__name__)


async def _route_menu(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the menu view of a menu callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a menu view, False otherwise.
    """
    match data.action, data.args:
        case cb.Action.MAIN, ():
            await menus.main_menu(update, context)
        case cb.Action.WEATHER, ():
            await menus.weather_menu(update, context)
        case cb.Action.FAVORITES, ():
            await menus.favorites_menu(update, context)
        case cb.Action.RENAME_MENU, ():
            await menus.rename_menu(update, context)
        case cb.Action.TRAIN, (raw,) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.train_menu(update, context, transport)
        case cb.Action.LINE, (raw, line) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.line_menu(update, context, transport, line)
        case cb.Action.STATIONS, (raw, line, initial) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.station_menu(update, context, transport, line, initial)
        case cb.Action.BUS, (raw,) if (
            transport := parse_transport(raw)
        ) is not None:
            await menus.bus_menu(update, context, transport)
        case _:
            return False
    return True


async def _route_stop(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the stop view or favorite action of a stop callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action matched a stop view, False otherwise.

    Raises:
        ValueError: If the station identifier is not numeric.
    """
    match data.action, data.args:
        case cb.Action.TIME, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_stop(update, context, transport, station_id)
        case cb.Action.TIME_TRAIN, (raw, line, initial, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_train_stop(
                update,
                context,
                transport,
                station_id,
                stops.TrainNav(line=line, initial=initial),
            )
        case cb.Action.TIME_FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.show_favorite(update, context, transport, station_id)
        case cb.Action.FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.add_favorite(update, context, transport, station_id)
        case cb.Action.UNFAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.del_favorite(update, context, transport, station_id)
        case cb.Action.RENAME_FAV, (raw, station_id) if (
            transport := parse_transport(raw)
        ) is not None:
            await stops.rename_favorite_prompt(
                update, context, transport, station_id
            )
        case _:
            return False
    return True


async def _route(
    update: Update,
    context: CustomContext,
    data: cb.CallbackData,
) -> bool:
    """Call the view of the action of a decoded callback.

    Args:
        update: Update that triggered the callback.
        context: Telegram context holding the bot data and cache.
        data: Decoded callback whose action is routed.

    Returns:
        True if the action and its arguments matched a view, False if
        the number or the value of the arguments is not valid.

    Raises:
        ValueError: If the station identifier is not numeric.
    """
    if await _route_menu(update, context, data):
        return True
    return await _route_stop(update, context, data)


async def button_handler(update: Update, context: CustomContext) -> None:
    """Handle a press on an inline keyboard button.

    Callbacks of inline messages refresh the arrival times in place.
    Other callbacks require a registered user and are routed to the
    view of their action. Invalid callbacks are ignored.

    Args:
        update: Update carrying the callback query.
        context: Telegram context holding the bot data and cache.
    """
    query = update.callback_query
    if query is None or not isinstance(query.data, str):
        return

    if query.inline_message_id is not None:
        await inline.edit_text(
            update, context, query.inline_message_id, query.data
        )
        return

    user_id = identity.uid(update)
    if user_id is None:
        return

    if not await context.bot_data["db"].user_exists(user_id):
        await replies.not_started_gui(update)
        return

    try:
        data = cb.CallbackData.parse(query.data)
    except ValueError:
        logger.warning("Ignored invalid callback: %r", query.data)
        await replies.answer(update)
        return

    try:
        routed = await _route(update, context, data)
    except ValueError:
        logger.exception("Failed to handle callback %r", query.data)
        await replies.answer(update, "Ha ocurrido un error")
        return

    if not routed:
        logger.warning("Ignored callback with invalid args: %r", query.data)
        await replies.answer(update)
