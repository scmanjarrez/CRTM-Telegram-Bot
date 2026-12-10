"""Admin command that refreshes the transport data and the plan index."""

from telegram import Update

from crtm_bot.catalog import download, loaders, plans
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext

_USAGE: str = "Uso: /actualizar [datos|planos]"
"""Usage message shown when the arguments are not recognized."""

_TARGETS: frozenset[str] = frozenset({"datos", "planos"})
"""Actions accepted as the optional argument of the command."""

_STALE: str = "se mantiene la copia anterior"
"""Note appended to the groups whose download failed."""


async def refresh(update: Update, context: CustomContext) -> None:
    """Refresh the transport data, the plan index, or both.

    Only users listed in the configured admin identifiers are served.
    Other users receive no reply. Without arguments both actions run;
    'datos' refreshes the transport data and 'planos' clears the plan
    index so that plans are downloaded again when requested.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    cfg = context.bot_data["config"]
    user = update.effective_user
    if user is None or user.id not in cfg.telegram.admin_ids:
        return

    db = context.bot_data["db"]
    args = context.args or []
    if len(args) > 1 or (args and args[0].lower() not in _TARGETS):
        await replies.send(update, db, _USAGE)
        return

    target = args[0].lower() if args else None
    lines: list[str] = []
    if target in (None, "datos"):
        lines.append(await _refresh_data(context))
    if target in (None, "planos"):
        lines.append(await _clear_plans(context))
    await replies.send(update, db, "\n".join(lines))


async def _refresh_data(context: CustomContext) -> str:
    """Re-download the API data and rebuild the in-memory cache.

    Groups whose download failed keep their previous raw data files.
    If the cache cannot be rebuilt, the previous cache is kept.

    Args:
        context: Telegram context holding the bot data.

    Returns:
        Report with the status of each group, or an error message.
    """
    application = context.application
    try:
        status = await download.download_api_data(application, force=True)
        context.bot_data["cache"] = await loaders.load_cache(
            application, force=False
        )
    except OSError:
        return f"Error al actualizar los datos; {_STALE}."

    groups = [
        f"{group} ✅" if ok else f"{group} ⚠️ ({_STALE})"
        for group, ok in status.items()
    ]
    return "Datos: " + ", ".join(groups)


async def _clear_plans(context: CustomContext) -> str:
    """Empty the plan index and persist the empty index to disk.

    Args:
        context: Telegram context holding the bot data.

    Returns:
        Confirmation message, or an error message if the index file
        cannot be written.
    """
    index = context.bot_data["plan_index"]
    index.clear()
    try:
        await plans.save_plan_index(
            context.bot_data["config"].paths.plans_index_file, index
        )
    except OSError:
        return "Índice de planos vaciado, pero no se pudo guardar en disco."
    return "Índice de planos vaciado; se descargarán al pedirlos."
