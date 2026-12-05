"""Guards that restrict handlers to users that have started the bot."""

import functools
from collections.abc import Callable, Coroutine

from telegram import Update

from crtm_bot.telegram import identity, replies
from crtm_bot.telegram.context import CustomContext

type Handler = Callable[
    [Update, CustomContext], Coroutine[object, object, None]
]
"""Async callable that handles a Telegram update."""


def started_only(handler: Handler) -> Handler:
    """Run a handler only for users that have started the bot.

    Users that have not started the bot receive a reminder instead.

    Args:
        handler: Handler to guard.

    Returns:
        Handler that checks the user before calling the wrapped handler.
    """

    @functools.wraps(handler)
    async def wrapper(update: Update, context: CustomContext) -> None:
        """Check that the user exists before running the handler.

        Updates without a user are ignored.

        Args:
            update: Update that triggered the handler.
            context: Telegram context holding the bot data.
        """
        user_id = identity.uid(update)
        if user_id is None:
            return

        db = context.bot_data["db"]
        if not await db.user_exists(user_id):
            await replies.not_started(update, db)
            return
        await handler(update, context)

    return wrapper
