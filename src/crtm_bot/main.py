import logging
from datetime import time
from typing import Any
from zoneinfo import ZoneInfo

from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    JobQueue,
)

from crtm_bot import config, database
from crtm_bot.api import cache
from crtm_bot.private import bicimad_api, mbc_api, metro_api
from crtm_bot.telegram import bot

logger = logging.getLogger(__name__)


async def _daily_update_job(context: bot.CustomContext) -> None:
    context.bot_data["cache"] = await cache.load_cache()


def _setup_daily_updater(queue: JobQueue[bot.CustomContext]) -> None:
    update_time = time(hour=5, tzinfo=ZoneInfo("Europe/Madrid"))
    queue.run_daily(
        _daily_update_job,
        update_time,
        days=(0,),
        name="downloader_daily",
    )


async def _post_init(
    application: bot.CustomApplication,
) -> None:
    application.bot_data["config"] = config.load_config()
    application.bot_data["cache"] = await cache.load_cache()

    application.bot_data["metro_api"] = metro_api.MetroApiManager()
    application.bot_data["bicimad_api"] = bicimad_api.BiciMadApiManager()
    application.bot_data["mbc_api"] = mbc_api.MbcApiManager()

    if application.job_queue is not None:
        _setup_daily_updater(application.job_queue)

    await application.bot.set_my_commands(bot.COMMANDS)


async def _post_stop(
    application: bot.CustomApplication,
) -> None:
    await application.bot.delete_my_commands()


async def _post_shutdown(
    application: bot.CustomApplication,
) -> None:
    await application.bot_data["bicimad_api"].close()
    await application.bot_data["mbc_api"].close()
    await application.bot_data["metro_api"].close()

def main() -> None:
    """Main function to start the bot."""
    logging.basicConfig(
        format=("%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
        level=logging.INFO,
    )

    if config.FILES.configuration.is_file():
        database.setup_db()
        cfg = config.load_config(config.FILES.configuration)

        context_types = ContextTypes(
            context=bot.CustomContext,
            user_data=dict[Any, Any],
            chat_data=dict[Any, Any],
            bot_data=bot.BotData,
        )

        app: bot.CustomApplication = (
            ApplicationBuilder()  # pyright: ignore[reportUnknownMemberType]
            .token(cfg.telegram.token)
            .context_types(context_types=context_types)
            .post_init(_post_init)
            .post_stop(_post_stop)
            .post_shutdown(_post_shutdown)
            .build()
        )
        bot.setup_handlers(app)  # pyright: ignore[reportUnknownMemberType]

        try:
            if cfg.bot.enable_webhooks:
                app.run_webhook(
                    webhook_url=cfg.bot.webhook_url,
                )
            else:
                app.run_polling()
        except KeyError:
            logger.exception(
                "New setting 'webhook' required in %s. "
                "Check README for more info.",
                config.FILES.configuration,
            )
    else:
        logger.exception("File %s not found.", config.FILES.configuration)
