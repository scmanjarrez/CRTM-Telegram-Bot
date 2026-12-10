"""Build the Telegram application and manage its lifecycle."""

import logging
from datetime import time
from zoneinfo import ZoneInfo

from telegram import MenuButtonCommands, MenuButtonWebApp, WebAppInfo
from telegram.error import TelegramError
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    JobQueue,
)

from crtm_bot import settings
from crtm_bot.apis.bicimad.auth import BiciMadCredentials
from crtm_bot.apis.bicimad.client import BiciMadClient
from crtm_bot.apis.mbc.auth import MbcCredentials
from crtm_bot.apis.mbc.client import MbcClient
from crtm_bot.apis.mbc.options import RequestPacing, WeatherQuery
from crtm_bot.apis.metro.client import MetroClient
from crtm_bot.catalog import loaders
from crtm_bot.catalog.plans import load_plan_index
from crtm_bot.db import repository
from crtm_bot.domain.fares import load_fares
from crtm_bot.settings import AppConfig, BotConfig
from crtm_bot.telegram import handler_registry
from crtm_bot.telegram.context import (
    BotData,
    CustomApplication,
    CustomContext,
    UserData,
)

logger = logging.getLogger(__name__)


async def _daily_update_job(context: CustomContext) -> None:
    """Refresh the transport cache stored in bot data.

    Args:
        context: Telegram callback context of the scheduled job.
    """
    try:
        context.bot_data["cache"] = await loaders.load_cache(
            context.application, force=True
        )
    except (FileNotFoundError, OSError):
        logger.exception("Daily cache update failed, keeping current cache.")


def _setup_daily_updater(
    queue: JobQueue[CustomContext],
    bot_cfg: BotConfig,
) -> None:
    """Schedule the daily cache update job.

    Args:
        queue: Job queue of the Telegram application.
        bot_cfg: Bot settings holding the update hour, weekday and timezone.
    """
    update_time = time(
        hour=bot_cfg.daily_update_hour,
        tzinfo=ZoneInfo(bot_cfg.timezone),
    )
    _ = queue.run_daily(
        _daily_update_job,
        update_time,
        days=(bot_cfg.daily_update_day,),
        name="downloader_daily",
    )


async def post_init(
    application: CustomApplication,
    *,
    publish: bool = True,
) -> None:
    """Load configuration, API managers, database and initial cache.

    Invoked by server.runner when the application starts. The Telegram
    commands and chat menu button are only published when requested,
    so the dev mode can run without any call to the Telegram API.

    Args:
        application: Telegram application being initialized.
        publish: Publish the bot commands and the chat menu button to
            Telegram. Set to False to avoid any Telegram API call.
    """
    application.bot_data["config"] = settings.load_config()
    cfg = application.bot_data["config"]
    force = application.bot_data["force_download"]

    application.bot_data["fares"] = load_fares()
    application.bot_data["plan_locks"] = {}
    if force:
        cfg.paths.plans_index_file.unlink(missing_ok=True)
    application.bot_data["plan_index"] = await load_plan_index(
        cfg.paths.plans_index_file
    )

    cfg.paths.database_file.parent.mkdir(parents=True, exist_ok=True)
    db = repository.CRTMDatabase(cfg.paths.database_file)
    await db.setup()
    application.bot_data["db"] = db

    application.bot_data["metro"] = MetroClient(
        certificate_path=cfg.api.metro_api_certificate,
        timeout_seconds=cfg.api.request_timeout,
    )
    application.bot_data["bicimad"] = BiciMadClient(
        credentials=BiciMadCredentials(
            api_key=cfg.api.bicimad_api_key,
            client_id=cfg.api.bicimad_api_client_id,
        ),
        token_path=cfg.paths.bicimad_session_token_file,
        timeout_seconds=cfg.api.request_timeout,
    )
    application.bot_data["mbc"] = MbcClient(
        credentials=MbcCredentials(
            api_key=cfg.api.mbc_api_key,
            certificate=cfg.api.mbc_api_certificate,
            client_id=cfg.api.mbc_api_client_id,
            gmp_id=cfg.api.mbc_api_gmp_id,
        ),
        token_path=cfg.paths.mbc_refresh_token_file,
        timeout_seconds=cfg.api.request_timeout,
        pacing=RequestPacing(
            min_delay_seconds=cfg.api.mbc_request_delay_min,
            max_delay_seconds=cfg.api.mbc_request_delay_max,
        ),
        weather=WeatherQuery(
            lat=cfg.api.weather_lat,
            lng=cfg.api.weather_lng,
            lang=cfg.api.weather_lang,
            app_id=cfg.api.weather_app_id,
        ),
    )

    application.bot_data["cache"] = await loaders.load_cache(
        application, force=force
    )

    if application.job_queue is not None:
        _setup_daily_updater(application.job_queue, cfg.bot)

    if not publish:
        return
    _ = await application.bot.set_my_commands(handler_registry.COMMANDS)
    try:
        if cfg.webapp.url is not None:
            _ = await application.bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="Abrir app",
                    web_app=WebAppInfo(url=cfg.webapp.url),
                ),
            )
        else:
            _ = await application.bot.set_chat_menu_button(
                menu_button=MenuButtonCommands(),
            )
    except TelegramError:
        logger.warning("Could not set the chat menu button.", exc_info=True)


async def post_stop(
    application: CustomApplication,
) -> None:
    """Remove the bot commands when the application stops.

    Invoked by server.runner when the application stops.

    Args:
        application: Telegram application being stopped.
    """
    _ = await application.bot.delete_my_commands()


async def post_shutdown(
    application: CustomApplication,
) -> None:
    """Close API clients and the database connection.

    Invoked by server.runner when the application shuts down.

    Args:
        application: Telegram application being shut down.
    """
    await application.bot_data["bicimad"].close()
    await application.bot_data["mbc"].close()
    await application.bot_data["metro"].close()
    await application.bot_data["db"].dispose()


def build_application(
    cfg: AppConfig,
    *,
    force_download: bool = False,
) -> CustomApplication:
    """Build the Telegram application with handlers and context types.

    Creates the application bound to the configured bot token, attaches
    the custom context types, and registers the bot handlers. Lifecycle
    hooks are not attached here; server.runner invokes them. The force
    flag is stored in bot data so the startup hook can bypass fresh
    local downloads.

    Args:
        cfg: Application configuration holding the Telegram token.
        force_download: Download the data even when the raw files are
            still fresh.

    Returns:
        The configured Telegram application, ready to run.
    """
    context_types = ContextTypes(
        context=CustomContext,
        user_data=UserData,
        chat_data=dict[str, object],
        bot_data=BotData,
    )

    app: CustomApplication = (
        ApplicationBuilder()  # pyright: ignore[reportAssignmentType]
        .token(cfg.telegram.token)
        .context_types(context_types=context_types)
        .get_updates_connection_pool_size(2)
        .build()
    )
    app.bot_data["force_download"] = force_download
    handler_registry.register_handlers(app)
    return app
