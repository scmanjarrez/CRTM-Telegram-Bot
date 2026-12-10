"""Resolve the Telegram identity of an update."""

from telegram import Update


def uid(update: Update) -> int | None:
    """Return the chat identifier of the effective message.

    Args:
        update: Update to inspect.

    Returns:
        The chat identifier, or None if there is no effective message.
    """
    if update.effective_message is None:
        return None

    return update.effective_message.chat.id
