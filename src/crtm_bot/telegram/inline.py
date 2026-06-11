from contextlib import suppress

import telegram.error
from telegram import InlineQueryResultArticle, InputTextMessageContent, Update
from telegram.constants import ParseMode

# from crtm.utils import LOGO
from crtm_bot.telegram import bot


async def edit_text(
    update: Update,
    context: bot.CustomContext,
    message_id: str,
    callback_data: str,
):
    kb = []
    args = callback_data.split("_")
    text, _ = ut.text_transport(args[-2], args[-1])
    gui._answer(update)
    gui.add_upd_button(kb, callback_data)
    with suppress(telegram.error.BadRequest):
        await context.bot.edit_message_text(
            "".join(text),
            inline_message_id=message_id,
            parse_mode=ParseMode.HTML,
            reply_markup=gui.markup([("🔃 Actualizar 🔃", callback_data)]),
        )


async def inline_message(update: Update, context: bot.CustomContext) -> None:
    chosen = update.chosen_inline_result
    if chosen is not None and chosen.inline_message_id is not None:
        await edit_text(
            update, context, chosen.inline_message_id, chosen.result_id
        )


async def inline_query(update: Update, _: bot.CustomContext) -> None:
    query = update.inline_query.query
    if query == "":
        return

    args = query.split()
    cmd = ut.normalize(args[0]).lower()
    results = []
    if len(args) > 1:
        if cmd in ut.CMD_TRANS:
            transport, stype = ut.CMD_TRANS[cmd]
            if transport == "bici":
                msg = f"estadísticas de {stype}"
            else:
                msg = f"tiempos en {stype}"
            if ut.is_bus(transport) and ut.is_int(args[1]):
                match, index = ut.stopnumber_match(transport, args[1])
                if match:
                    stop, stop_id = ut.transport_info(transport, index)
                    stop_id = stop_id.split("_")[-1]
                    results.append(
                        ut.result(
                            transport,
                            f"time_inline_{transport}_{index}",
                            f"{msg} {stop} ({stop_id})",
                        )
                    )
            else:
                matches = ut.stopname_matches(transport, args[1:], inline=True)
                for match in matches:
                    results.append(
                        ut.result(transport, match[1], f"{msg} {match[0]}")
                    )
        else:
            return
    else:
        return
    update.inline_query.answer(results[:50])


def result(transport: str, response_id: str, text: str):
    _msg = text.split()
    pref = _msg[:3]
    sta = _msg[3:]
    return InlineQueryResultArticle(
        id=response_id,
        title=text.capitalize(),
        input_message_content=InputTextMessageContent(
            f"Recopilando {' '.join(pref)} <b>{' '.join(sta)}</b>",
            parse_mode=ParseMode.HTML,
        ),
        reply_markup=gui.markup([("🔃 Actualizar 🔃", response_id)]),
        thumbnail_url=f"{LOGO}/{transport}.png",
        thumbnail_height=48,
        thumbnail_width=48,
    )
