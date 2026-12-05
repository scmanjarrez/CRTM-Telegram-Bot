"""Configure logging and run the CRTM Telegram bot."""

import logging

from crtm_bot import paths, settings
from crtm_bot.telegram import application

logger = logging.getLogger(__name__)


def main() -> None:
    """Configure logging and start the bot.

    Loads the configuration, builds the Telegram application and runs it
    either as a webhook server or by polling, depending on the
    'use_webhooks' setting.
    """
    logging.basicConfig(
        format=("%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
        level=logging.INFO,
    )
    # Telegram API URLs embed the bot token: keep HTTP client and PTB
    # logs (telegram.ext.ExtBot, telegram.Bot) quiet.
    for name in ("httpx", "httpx2", "httpcore", "telegram"):
        logging.getLogger(name).setLevel(logging.WARNING)

    if not paths.FILES.configuration.is_file():
        logger.error("File %s not found.", paths.FILES.configuration)
        return

    cfg = settings.load_config()
    logging.getLogger().setLevel(cfg.bot.log_level)

    app = application.build_application(cfg)

    if cfg.bot.use_webhooks:
        app.run_webhook(
            listen=cfg.bot.webhook_listen,
            port=cfg.bot.webhook_port,
            url_path=cfg.bot.webhook_url_path,
            webhook_url=cfg.bot.webhook_url,
            secret_token=cfg.bot.webhook_secret_token,
        )
    else:
        app.run_polling()
