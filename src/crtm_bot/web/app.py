"""Starlette application serving webhooks, the JSON API and the web app."""

import hmac
import logging
from collections.abc import Awaitable, Callable
from typing import TypeGuard

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import BaseRoute, Mount, Route
from starlette.staticfiles import StaticFiles
from telegram import Update

from crtm_bot.services.arrivals import ArrivalsService
from crtm_bot.settings import AppConfig
from crtm_bot.telegram.context import CustomApplication
from crtm_bot.web.api import routes as api_routes
from crtm_bot.web.http import ApiError, api_error_handler

logger = logging.getLogger(__name__)


def _is_json_object(value: object) -> TypeGuard[dict[str, object]]:
    """Check whether a decoded JSON value is an object.

    Args:
        value: Value produced by decoding a request body.

    Returns:
        True when the value is a dictionary, False otherwise.
    """
    return isinstance(value, dict)


def _webhook_handler(
    ptb_app: CustomApplication,
    secret_token: str | None,
) -> Callable[[Request], Awaitable[Response]]:
    """Build the handler that queues Telegram updates.

    The returned coroutine rejects requests whose secret header does not
    match 'secret_token' when one is configured.

    Args:
        ptb_app: Telegram application whose update queue receives updates.
        secret_token: Optional secret expected in the secret header.

    Returns:
        An async request handler for the webhook route.
    """

    async def _webhook(request: Request) -> Response:
        """Validate a webhook request and enqueue its update.

        Args:
            request: Incoming HTTP request carrying a Telegram update.

        Returns:
            An empty 200 response when the update is queued, 400 for
            invalid payloads, or 403 for a mismatched secret token.
        """
        if secret_token is not None:
            header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
            if not hmac.compare_digest(
                header.encode(),
                secret_token.encode(),
            ):
                return Response(status_code=403)
        try:
            payload: object = await request.json()
        except ValueError:
            return Response(status_code=400)
        if not _is_json_object(payload):
            return Response(status_code=400)
        update = Update.de_json(payload, ptb_app.bot)
        await ptb_app.update_queue.put(update)
        return Response(status_code=200)

    return _webhook


async def _healthz(_request: Request) -> PlainTextResponse:
    """Report that the HTTP server is alive.

    Args:
        _request: Incoming HTTP request, unused.

    Returns:
        A plain text response containing 'ok'.
    """
    return PlainTextResponse("ok")


def create_app(ptb_app: CustomApplication, cfg: AppConfig) -> Starlette:
    """Create the Starlette app serving webhooks, the API and the web app.

    The webhook route is only mounted when webhooks are enabled. The web
    app is served from 'webapp.static_dir' when that directory exists and
    is skipped with a warning otherwise.

    Args:
        ptb_app: Telegram application that receives webhook updates.
        cfg: Complete application configuration.

    Returns:
        The configured Starlette application.
    """
    routes: list[BaseRoute] = []
    if cfg.bot.use_webhooks:
        webhook_path = "/" + cfg.bot.webhook_url_path.strip("/")
        routes.append(
            Route(
                webhook_path,
                _webhook_handler(ptb_app, cfg.bot.webhook_secret_token),
                methods=["POST"],
            ),
        )
    routes.append(Route("/healthz", _healthz, methods=["GET"]))
    routes.append(Mount("/api", routes=api_routes))

    static_dir = cfg.webapp.static_dir
    if static_dir.is_dir():
        routes.append(
            Mount(
                "/app",
                app=StaticFiles(directory=static_dir, html=True),
            ),
        )
    else:
        logger.warning(
            "Web app directory %s not found, skipping /app mount",
            static_dir,
        )

    app = Starlette(
        routes=routes,
        exception_handlers={ApiError: api_error_handler},
    )
    app.state.ptb = ptb_app
    app.state.arrivals = ArrivalsService(ptb_app.bot_data)
    return app
