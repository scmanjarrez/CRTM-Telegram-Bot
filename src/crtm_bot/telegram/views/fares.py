"""Fare views that show the static fare table by groups."""

import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update

from crtm_bot.domain.fares import FareGroup
from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram import replies
from crtm_bot.telegram.context import CustomContext
from crtm_bot.telegram.handlers import guards
from crtm_bot.telegram.markup.common import build_markup, make_button


def _group_text(group: FareGroup) -> str:
    """Build the HTML lines of the items of a fare group.

    Args:
        group: Fare group whose items are listed.

    Returns:
        HTML text with one bullet per item and its optional note.
    """
    lines: list[str] = []
    for item in group.items:
        name = html.escape(item.name)
        price = html.escape(item.price)
        line = f"• {name}: <b>{price}</b>"
        if item.note is not None:
            line += f" ({html.escape(item.note)})"
        lines.append(line)
    return "\n".join(lines)


async def fares_menu(update: Update, context: CustomContext) -> None:
    """Show the fare groups as one button per group.

    Args:
        update: Update that triggered the menu.
        context: Telegram context holding the bot data.
    """
    await replies.answer(update)
    table = context.bot_data["fares"]
    rows = [
        [make_button(group.name, cb.fares(idx))]
        for idx, group in enumerate(table.groups)
    ]
    await replies.reply_or_edit(
        update,
        context.bot_data["db"],
        "<b>Tarifas</b>\nElige una categoría",
        build_markup(rows),
    )


@guards.started_only
async def fares_command(update: Update, context: CustomContext) -> None:
    """Handle the /tarifas command by showing the fare groups.

    Args:
        update: Update that triggered the command.
        context: Telegram context holding the bot data.
    """
    await fares_menu(update, context)


async def show_fares_group(
    update: Update, context: CustomContext, index: int
) -> None:
    """Show the items of one fare group with the official source link.

    Args:
        update: Update that triggered the view.
        context: Telegram context holding the bot data.
        index: Position of the fare group to show.
    """
    table = context.bot_data["fares"]
    if not 0 <= index < len(table.groups):
        await replies.answer(update, "Categoría no válida")
        return
    await replies.answer(update)
    group = table.groups[index]
    text = (
        f"<b>{html.escape(group.name)}</b>\n"
        f"{_group_text(group)}\n\n"
        f"Vigente desde {table.valid_from:%d/%m/%Y}"
    )
    nav = build_markup([[make_button("« Tarifas", cb.fares())]])
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="Fuente oficial", url=str(table.source)
                )
            ],
            *nav.inline_keyboard,
        ]
    )
    await replies.reply_or_edit(update, context.bot_data["db"], text, markup)
