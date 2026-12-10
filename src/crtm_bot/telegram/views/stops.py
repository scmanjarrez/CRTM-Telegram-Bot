"""Stop arrival views and favorite actions of the Telegram bot."""

from contextlib import suppress

import telegram.error
from pydantic import BaseModel, Field
from telegram import InlineKeyboardMarkup, Message, Update

from crtm_bot.catalog import search
from crtm_bot.domain.transport import TRANSPORT_LABEL, StationRef, Transport
from crtm_bot.telegram import arrival_texts, identity, replies
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.context import CustomContext, PendingAction
from crtm_bot.telegram.markup import navigation as nav_kb
from crtm_bot.telegram.markup import stops as stop_kb
from crtm_bot.telegram.markup.common import Button
from crtm_bot.telegram.views import menus


class TrainNav(BaseModel, frozen=True):
    """Browsing state a Metro or Cercanias station was opened from.

    Attributes:
        line: Line identifier the station was browsed from.
        initial: Initial letter used to list the station.
    """

    line: str = Field(
        description="Line identifier the station was browsed from.",
    )
    initial: str = Field(
        description="Initial letter used to list the station.",
    )


def _resolve(
    context: CustomContext, transport: Transport, station_id: str
) -> StationRef | None:
    """Look up a stop or station in the transport cache.

    Args:
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        The stop reference, or None if it is not in the cache.
    """
    return search.get_station(context.bot_data["cache"], transport, station_id)


async def _not_found(update: Update, context: CustomContext) -> None:
    """Reply with the error shown when a stop is not in the cache.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data.
    """
    await replies.answer(update)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "No existe la parada o estación solicitada.",
        nav_kb.back_menu_kb(),
    )


async def _drop_favorite_button(update: Update) -> None:
    """Remove the save-favorite button from the message of the callback.

    Every row holding a button whose callback starts with the favorite
    action prefix is dropped. Web app buttons have no callback data and
    are kept.

    Args:
        update: Update whose callback query message is edited.
    """
    query = update.callback_query
    if query is None or not isinstance(query.message, Message):
        return
    markup = query.message.reply_markup
    if markup is None:
        return
    fav_prefix = f"{cb.Action.FAV.value}_"
    rows = [
        list(row)
        for row in markup.inline_keyboard
        if not any(
            isinstance(button.callback_data, str)
            and button.callback_data.startswith(fav_prefix)
            for button in row
        )
    ]
    if len(rows) == len(markup.inline_keyboard):
        return
    with suppress(telegram.error.BadRequest):
        _ = await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(rows)
        )


def _train_back(transport: Transport, nav: TrainNav) -> list[Button]:
    """Build the navigation buttons of a Metro or Cercanias station.

    Args:
        transport: Transport network of the station.
        nav: Line and initial letter the station was browsed from.

    Returns:
        Buttons back to the station list, the line, the lines and menu.
    """
    return [
        Button(
            text="« Estaciones",
            callback_data=cb.stations(
                transport, nav.line, nav.initial
            ).encode(),
        ),
        Button(
            text="« Línea",
            callback_data=cb.line(transport, nav.line).encode(),
        ),
        Button(
            text="« Líneas",
            callback_data=cb.train(transport).encode(),
        ),
        Button(text="« Menú", callback_data=cb.main().encode()),
    ]


async def show_stop(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
    *,
    nav: TrainNav | None = None,
) -> None:
    """Show the arrival times of a stop with its action buttons.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.
        nav: Optional browsing state of a Metro or Cercanias station.
            When given, adds navigation buttons and keeps them on refresh.
    """
    await replies.answer(update)
    ref = _resolve(context, transport, station_id)
    if ref is None:
        await _not_found(update, context)
        return

    back: list[Button] | None = None
    refresh: cb.CallbackData | None = None
    if nav is not None:
        back = _train_back(transport, nav)
        refresh = cb.time_train(transport, nav.line, nav.initial, station_id)

    db = context.bot_data["db"]
    user_id = identity.uid(update)
    is_favorite = False
    if user_id is not None:
        is_favorite = await db.favorite_exists(user_id, transport, station_id)
    text = await arrival_texts.stop_text(context, ref)
    await replies.reply_or_edit(
        update,
        db,
        text,
        stop_kb.stop_kb(
            ref,
            is_favorite=is_favorite,
            app_url=context.bot_data["config"].webapp.url,
            back=back,
            refresh=refresh,
        ),
    )


async def show_train_stop(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
    nav: TrainNav,
) -> None:
    """Show a Metro or Cercanias station with train navigation buttons.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the station.
        station_id: Identifier of the station.
        nav: Line and initial letter the station was browsed from.
    """
    await show_stop(update, context, transport, station_id, nav=nav)


async def show_favorite(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
) -> None:
    """Show the arrival times of a favorite stop.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the favorite stop.
        station_id: Identifier of the favorite stop.
    """
    await replies.answer(update)
    ref = _resolve(context, transport, station_id)
    if ref is None:
        await _not_found(update, context)
        return

    text = await arrival_texts.stop_text(context, ref)
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        text,
        stop_kb.favorite_stop_kb(
            ref,
            app_url=context.bot_data["config"].webapp.url,
        ),
    )


async def add_favorite(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
) -> None:
    """Save a stop as favorite and hide the save button.

    Args:
        update: Update that triggered the action.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the stop.
        station_id: Identifier of the stop to save.
    """
    user_id = identity.uid(update)
    ref = _resolve(context, transport, station_id)
    if user_id is None or ref is None:
        await replies.answer(update, "No se pudo guardar la parada.")
        return

    await context.bot_data["db"].add_favorite(
        user_id, transport, station_id, alias=ref.name
    )
    await replies.answer(update, "Guardada en favoritos.")
    await _drop_favorite_button(update)


async def del_favorite(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
) -> None:
    """Remove a stop from favorites and show the favorites menu.

    Args:
        update: Update that triggered the action.
        context: Telegram context holding the bot data and cache.
        transport: Transport network of the stop.
        station_id: Identifier of the stop to remove.
    """
    user_id = identity.uid(update)
    if user_id is not None:
        await context.bot_data["db"].del_favorite(
            user_id, transport, station_id
        )
    await menus.favorites_menu(update, context)


async def rename_favorite_prompt(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
) -> None:
    """Ask the user for a new alias and wait for the next message.

    Args:
        update: Update that triggered the action.
        context: Telegram context holding the bot data and user data.
        transport: Transport network of the favorite stop.
        station_id: Identifier of the favorite stop to rename.
    """
    await replies.answer(update)
    if context.user_data is None:
        return

    context.user_data["pending"] = PendingAction(
        kind="rename",
        transport=transport,
        station_id=station_id,
    )
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "Escribe el nuevo nombre para la parada/estación.",
        None,
    )


async def send_venue(
    update: Update,
    context: CustomContext,
    transport: Transport,
    station_id: str,
) -> None:
    """Send the map location of a stop as a venue message.

    Looks the stop up in the cache and sends its coordinates to the chat
    of the update. The arrival-times message is left untouched. Replies
    with an error text when the stop is unknown or the update has no
    chat.

    Args:
        update: Update that triggered the action.
        context: Telegram context holding the bot and cache.
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.
    """
    await replies.answer(update)
    record = search.get_record(
        context.bot_data["cache"], transport, station_id
    )
    chat = update.effective_chat
    if record is None or chat is None:
        await replies.answer(
            update, "No existe la parada o estación solicitada."
        )
        return

    _ = await context.bot.send_venue(
        chat_id=chat.id,
        latitude=record.lat,
        longitude=record.lon,
        title=record.name,
        address=f"{TRANSPORT_LABEL[transport]} · {station_id}",
    )
