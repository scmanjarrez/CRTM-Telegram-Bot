"""Module for setting up the Telegram bot and its handlers."""

import logging
from typing import Any, TypedDict

from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    ApplicationHandlerStop,
    CallbackContext,
    CallbackQueryHandler,
    ChosenInlineResultHandler,
    CommandHandler,
    ExtBot,
    InlineQueryHandler,
    JobQueue,
    MessageHandler,
    TypeHandler,
    filters,
)

from crtm_bot import config
from crtm_bot.api import cache
from crtm_bot.private import bicimad_api, mbc_api, metro_api

# from crtm_bot.telegram import callbacks, commands, inline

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
    BotCommand("ayuda", "Lista de comandos"),
    BotCommand("sugerir", "Enviar una sugerencia"),
    BotCommand("informar", "Informar sobre un problema"),
    BotCommand("donar", "Hacer un donativo (ko-fi)"),
    BotCommand("borrar", "Elimina toda la información sobre ti"),
)


class BotData(TypedDict):
    """Type of Application.bot_data dictionary."""

    config: config.AppConfig
    cache: cache.AppCache
    token_manager: mbc_api.FirebaseTokenManager
    metro_api: metro_api.MetroApiManager
    bicimad_api: bicimad_api.BiciMadApiManager
    mbc_api: mbc_api.MbcApiManager


class CustomContext(
    CallbackContext[ExtBot[None], dict[Any, Any], dict[Any, Any], BotData]
):
    """Custom class for context."""


CustomApplication = Application[
    ExtBot[None],
    CustomContext,
    dict[Any, Any],
    dict[Any, Any],
    BotData,
    JobQueue[CustomContext],
]


async def _auth_gate(update: Update, context: CustomContext) -> None:
    """Silently drop updates from users not in allowed_ids."""
    user = update.effective_user
    cfg = context.bot_data["config"]
    allowed_ids = cfg.telegram.admin_ids

    if user is None or user.id not in allowed_ids:
        raise ApplicationHandlerStop


def setup_handlers(application: CustomApplication) -> None:
    """Add handlers to the application."""
    application.add_handler(TypeHandler(Update, _auth_gate), group=-1)

    application.add_handler(
        CommandHandler(
            "start", commands.start, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "menu", commands.menu, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "tiempo", commands.weather, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "bici", commands.times, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "metro", commands.times, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "cercanias", commands.times, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "emt", commands.times, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "interurbano",
            commands.times,
            filters=~filters.UpdateType.EDITED,
        )
    )
    application.add_handler(
        CommandHandler(
            "favoritos",
            commands.favorites,
            filters=~filters.UpdateType.EDITED,
        )
    )
    application.add_handler(
        CommandHandler(
            "renombrar",
            commands.rename,
            filters=~filters.UpdateType.EDITED,
        )
    )
    application.add_handler(
        CommandHandler(
            "ayuda", commands.bot_help, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "sugerir", commands.suggest, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "informar", commands.report, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "donar", commands.donate, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "borrar", commands.remove, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "stop", commands.remove, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "privacidad", commands.privacy, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        CommandHandler(
            "privacy", commands.privacy, filters=~filters.UpdateType.EDITED
        )
    )
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.UpdateType.EDITED, commands.text
        )
    )
    application.add_handler(CallbackQueryHandler(callbacks.button_handler))
    application.add_handler(InlineQueryHandler(inline.inline_query))
    application.add_handler(ChosenInlineResultHandler(inline.inline_message))
