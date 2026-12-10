"""Configure logging and run the CRTM Telegram bot."""

import argparse
import asyncio
import logging

from crtm_bot import paths, settings
from crtm_bot.server import runner

logger = logging.getLogger(__name__)


def main() -> None:
    """Parse the command line, configure logging and serve HTTP.

    Loads the configuration and serves HTTP until stopped. The server
    hosts the webhook, the JSON API and the web app, and the Telegram
    updates are received by polling or by webhook, depending on the
    'use_webhooks' setting. The '--force-download' flag ignores the
    cache expiry and downloads the catalogs and plans again. The '--dev'
    flag runs only the HTTP server, without connecting to Telegram.
    """
    parser = argparse.ArgumentParser(
        prog="crtm-bot",
        description="Run the CRTM Telegram bot.",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help=("ignore cache expiry and download the catalogs and plans again"),
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help=(
            "run only the HTTP server (API and web app), "
            "without connecting to Telegram"
        ),
    )
    args = parser.parse_args()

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

    try:
        asyncio.run(
            runner.serve(
                cfg,
                force_download=args.force_download,
                dev=args.dev,
            ),
        )
    except KeyboardInterrupt:
        logger.info("Stopped.")
