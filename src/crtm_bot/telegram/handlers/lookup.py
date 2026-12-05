"""Command handlers that look up stops, favorites and renames."""

from collections.abc import Mapping
from types import MappingProxyType

from telegram import Update

from crtm_bot.catalog import search
from crtm_bot.domain.transport import COMMAND_TRANSPORT, STOP_NOUN
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup import stops as stop_kb
from crtm_bot.telegram.views import menus, stops

_TIMES_HINTS: Mapping[str, str] = MappingProxyType(
    {
        "bici": (
            "Es necesario que me indiques un nombre o número.\n\n"
            "<b>Ejemplos</b>:\n- /bici <code>casal</code>\n"
            "- /bici <code>77</code>"
        ),
        "metro": (
            "Es necesario que me indiques un nombre.\n\n"
            "<b>Ejemplo</b>:\n- /metro <code>príncipe</code>"
        ),
        "cercanias": (
            "Es necesario que me indiques un nombre.\n\n"
            "<b>Ejemplo</b>:\n- /cercanias <code>atocha</code>"
        ),
        "emt": (
            "Es necesario que me indiques un nombre o número.\n\n"
            "<b>Ejemplos</b>:\n- /emt <code>aluche</code>\n"
            "- /emt <code>658</code>"
        ),
        "interurbano": (
            "Es necesario que me indiques un nombre o número.\n\n"
            "<b>Ejemplos</b>:\n- /interurbano <code>aluche</code>\n"
            "- /interurbano <code>10866</code>"
        ),
    }
)
"""Usage hint sent when a time query has no arguments, per command."""


def _command_name(message_text: str) -> str:
    """Return the bot command name without slash or bot username.

    Args:
        message_text: Full text of the command message.

    Returns:
        Command name, for example 'metro' for '/metro@bot arg'.
    """
    return message_text.split(maxsplit=1)[0].removeprefix("/").split("@", 1)[0]


@guards.started_only
async def times(update: Update, context: CustomContext) -> None:
    """Show the stop matching a number or search words.

    Numeric arguments are looked up as stop numbers first, then the
    arguments are searched as words in the station names.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    message = update.message
    if message is None or message.text is None:
        return

    db = context.bot_data["db"]
    cmd = _command_name(message.text)
    transport = COMMAND_TRANSPORT[cmd]
    args = context.args or []
    if not args:
        await replies.send(update, db, _TIMES_HINTS[cmd])
        return

    cache = context.bot_data["cache"]
    if args[0].isdecimal():
        ref = search.find_stop_by_number(cache, transport, args[0])
        if ref is not None:
            await stops.show_stop(update, context, transport, ref.station_id)
            return

    refs = search.search_stations(cache, transport, args)
    if not refs:
        await replies.send(
            update,
            db,
            f"No se ha encontrado ninguna {STOP_NOUN[transport]} "
            "con ese criterio",
        )
        return
    await replies.send(
        update,
        db,
        "Estas coincidencias encajan con tu búsqueda",
        stop_kb.suggestions_kb(refs),
    )


@guards.started_only
async def favorites(update: Update, context: CustomContext) -> None:
    """Show the favorites menu.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await menus.favorites_menu(update, context)


@guards.started_only
async def rename(update: Update, context: CustomContext) -> None:
    """Show the menu to rename a favorite stop.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await menus.rename_menu(update, context)
