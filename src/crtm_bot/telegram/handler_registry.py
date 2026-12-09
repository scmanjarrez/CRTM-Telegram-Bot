"""Register the command, callback and inline handlers of the bot."""

import logging

from telegram import BotCommand, Update
from telegram.ext import (
    ApplicationHandlerStop,
    CallbackQueryHandler,
    ChosenInlineResultHandler,
    CommandHandler,
    InlineQueryHandler,
    MessageHandler,
    filters,
)

from crtm_bot.telegram.context import CustomApplication, CustomContext
from crtm_bot.telegram.handlers import (
    account,
    admin,
    callbacks,
    conversation,
    info,
    inline,
    location,
    lookup,
)
from crtm_bot.telegram.views import fares, plans, routes

logger = logging.getLogger(__name__)


COMMANDS = (
    BotCommand("start", "Inicia el bot (obligatorio la primera vez)"),
    BotCommand("menu", "Menú interactivo"),
    BotCommand("tiempo", "Información sobre el tiempo"),
    BotCommand("bici", "Estadísticas de la estación de bicimad"),
    BotCommand("metro", "Tiempos de la estación de metro"),
    BotCommand("cercanias", "Tiempos de la estación de cercanías"),
    BotCommand("emt", "Tiempos de la parada de autobuses"),
    BotCommand("interurbano", "Tiempos de la parada de interurbano"),
    BotCommand("favoritos", "Lista de favoritos"),
    BotCommand("renombrar", "Renombrar un favorito"),
    BotCommand("cerca", "Paradas cercanas a tu ubicación"),
    BotCommand("linea", "Paradas de una línea de autobús"),
    BotCommand("planos", "Planos de transporte"),
    BotCommand("tarifas", "Billetes y abonos"),
    BotCommand("ayuda", "Lista de comandos"),
    BotCommand("sugerir", "Enviar una sugerencia"),
    BotCommand("informar", "Informar sobre un problema"),
    BotCommand("donar", "Hacer un donativo (ko-fi)"),
    BotCommand("borrar", "Elimina toda la información sobre ti"),
)
"""Bot commands published in the Telegram command menu."""


async def auth_gate(update: Update, context: CustomContext) -> None:
    """Silently drop updates from users not in allowed_ids.

    Args:
        update: Incoming update to check.
        context: Telegram context holding the bot configuration.

    Raises:
        ApplicationHandlerStop: If the user is not in the allowed IDs.
    """
    user = update.effective_user
    cfg = context.bot_data["config"]
    allowed_ids = cfg.telegram.admin_ids

    if user is None or user.id not in allowed_ids:
        raise ApplicationHandlerStop


def register_handlers(application: CustomApplication) -> None:
    """Add handlers to the application.

    Args:
        application: Application where the handlers are registered.
    """
    command_handlers = (
        ("start", account.start),
        ("menu", info.menu),
        ("tiempo", info.weather),
        ("bici", lookup.times),
        ("metro", lookup.times),
        ("cercanias", lookup.times),
        ("emt", lookup.times),
        ("interurbano", lookup.times),
        ("favoritos", lookup.favorites),
        ("renombrar", lookup.rename),
        ("cerca", location.nearby_command),
        ("linea", routes.line_command),
        ("planos", plans.plans_command),
        ("tarifas", fares.fares_command),
        ("actualizar", admin.refresh),
        ("ayuda", info.bot_help),
        ("sugerir", conversation.suggest),
        ("informar", conversation.report),
        ("donar", info.donate),
        ("borrar", account.remove),
        ("stop", account.remove),
        ("privacidad", account.privacy),
        ("privacy", account.privacy),
    )
    for name, callback in command_handlers:
        application.add_handler(
            CommandHandler(name, callback, filters=~filters.UpdateType.EDITED)
        )
    application.add_handler(
        MessageHandler(
            filters.LOCATION & ~filters.UpdateType.EDITED,
            location.location,
        )
    )
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.UpdateType.EDITED, conversation.text
        )
    )
    application.add_handler(CallbackQueryHandler(callbacks.button_handler))
    application.add_handler(InlineQueryHandler(inline.inline_query))
    application.add_handler(ChosenInlineResultHandler(inline.inline_message))
