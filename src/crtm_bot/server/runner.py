"""Run the Telegram application and the HTTP server together."""

import asyncio
import logging
import signal

import uvicorn
from telegram import Update

from crtm_bot.settings import AppConfig
from crtm_bot.telegram import application
from crtm_bot.telegram.context import CustomApplication
from crtm_bot.web import app as web_app

logger = logging.getLogger(__name__)


async def _start_updates(
    app: CustomApplication,
    cfg: AppConfig,
) -> None:
    """Register the webhook or start polling for incoming updates.

    Webhooks are registered with Telegram when enabled. Otherwise the
    updater starts polling for new updates.

    Args:
        app: Telegram application receiving the updates.
        cfg: Application configuration selecting the update mode.

    Raises:
        RuntimeError: If polling is requested but the application has
            no updater.
    """
    if cfg.bot.use_webhooks:
        url_path = cfg.bot.webhook_url_path.strip("/")
        base_url = cfg.bot.webhook_url.rstrip("/")
        _ = await app.bot.set_webhook(
            url=f"{base_url}/{url_path}" if url_path else base_url,
            secret_token=cfg.bot.webhook_secret_token,
            allowed_updates=Update.ALL_TYPES,
        )
        return
    if app.updater is None:
        msg = "Polling requires an application with an updater."
        raise RuntimeError(msg)
    await app.updater.start_polling(allowed_updates=Update.ALL_TYPES)


async def _serve_http(app: CustomApplication, cfg: AppConfig) -> None:
    """Serve the webhook, the JSON API and the web app until stopped.

    Args:
        app: Telegram application exposed through the HTTP server.
        cfg: Application configuration with the HTTP listen settings.
    """
    server = uvicorn.Server(
        uvicorn.Config(
            web_app.create_app(app, cfg),
            host=cfg.bot.webhook_listen,
            port=cfg.bot.webhook_port,
            access_log=False,
            log_config=None,
            log_level=cfg.bot.log_level.lower(),
        )
    )
    await server.serve()


async def _serve_dev(app: CustomApplication, cfg: AppConfig) -> None:
    """Serve only the HTTP server, without connecting to Telegram.

    Runs the startup hook without publishing commands and skips the
    initialization of the application, the updates and the polling.
    The shutdown hook runs only when the startup hook completed.

    Args:
        app: Telegram application exposed through the HTTP server.
        cfg: Application configuration with the HTTP listen settings.
    """
    logger.warning(
        "Dev mode: Telegram is disabled, only the HTTP server runs."
    )
    initialized = False
    try:
        await application.post_init(app, publish=False)
        initialized = True
        await _serve_http(app, cfg)
    finally:
        if initialized:
            await application.post_shutdown(app)


async def _stop(app: CustomApplication) -> None:
    """Stop the updater, the application and run the post-stop hook.

    Each step runs only when its component is still active. The updater
    is stopped first, then the application and finally the post-stop
    hook.

    Args:
        app: Telegram application to stop.
    """
    if app.updater is not None and app.updater.running:
        await app.updater.stop()
    if app.running:
        await app.stop()
    await application.post_stop(app)


async def serve(
    cfg: AppConfig,
    *,
    force_download: bool = False,
    dev: bool = False,
) -> None:
    """Start the Telegram application and serve HTTP until stopped.

    Runs the application lifecycle hooks around the updates and the
    uvicorn server that hosts the webhook, the JSON API and the web app.
    The shutdown hook runs only when the startup hook completed. In dev
    mode Telegram is not contacted and only the HTTP server runs.

    Args:
        cfg: Application configuration with bot, Telegram and HTTP
            settings.
        force_download: Download the data even when the raw files are
            still fresh.
        dev: Run only the HTTP server, without any Telegram connection.
    """
    app = application.build_application(cfg, force_download=force_download)
    if dev:
        await _serve_dev(app, cfg)
        return
    initialized = False
    async with app:
        try:
            await application.post_init(app)
            initialized = True
            await _start_updates(app, cfg)
            await app.start()
            await _serve_http(app, cfg)
        finally:
            # Ignore repeated SIGINT while cleaning up.
            _ = signal.signal(signal.SIGINT, signal.SIG_IGN)
            cleanup = asyncio.ensure_future(_stop(app))
            try:
                _ = await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                await cleanup
                raise
    if initialized:
        await application.post_shutdown(app)
