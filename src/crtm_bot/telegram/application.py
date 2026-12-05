"""Build the Telegram application and manage its lifecycle."""

import logging
from datetime import time
from zoneinfo import ZoneInfo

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
from crtm_bot.db import repository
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
            context.application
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


async def _post_init(
    application: CustomApplication,
) -> None:
    """Load configuration, API managers, database and initial cache.

    Args:
        application: Telegram application being initialized.
    """
    application.bot_data["config"] = settings.load_config()
    cfg = application.bot_data["config"]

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

    application.bot_data["cache"] = await loaders.load_cache(application)

    if application.job_queue is not None:
        _setup_daily_updater(application.job_queue, cfg.bot)

    _ = await application.bot.set_my_commands(handler_registry.COMMANDS)


async def _post_stop(
    application: CustomApplication,
) -> None:
    """Remove the bot commands when the application stops.

    Args:
        application: Telegram application being stopped.
    """
    _ = await application.bot.delete_my_commands()


async def _post_shutdown(
    application: CustomApplication,
) -> None:
    """Close API clients and the database connection.

    Args:
        application: Telegram application being shut down.
    """
    await application.bot_data["bicimad"].close()
    await application.bot_data["mbc"].close()
    await application.bot_data["metro"].close()
    await application.bot_data["db"].dispose()


def build_application(cfg: AppConfig) -> CustomApplication:
    """Build the Telegram application with handlers and lifecycle hooks.

    Creates the application bound to the configured bot token, attaches
    the custom context types and lifecycle callbacks, and registers the
    bot handlers.

    Args:
        cfg: Application configuration holding the Telegram token.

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
        ApplicationBuilder()  # pyright: ignore[reportUnknownMemberType, reportAssignmentType]
        .token(cfg.telegram.token)
        .context_types(context_types=context_types)
        .post_init(_post_init)
        .post_stop(_post_stop)
        .post_shutdown(_post_shutdown)
        .build()
    )
    handler_registry.register_handlers(app)
    return app
