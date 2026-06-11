from telegram import Update

from crtm_bot import database
from crtm_bot.telegram import bot
from crtm_bot.telegram import utils as tg_utils


async def start(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    text = HELP
    if not database.cached(user_id):
        database.add_user(user_id)
        text = f"Estupendo, ya podemos continuar.\n\n{HELP}"
    await tg_utils.send(update, text)


async def menu(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await gui.main_menu(update)


async def weather(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await gui.weather_menu(update)


async def times(update: Update, context: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        msg = "Es necesario que me indiques un nombre"
        suggs = []
        cmd = update.message.text.split()[0]
        if cmd == "/metro":
            msg = f"{msg}.\n\n<b>Ejemplo</b>:\n- /metro <code>príncipe</code>"
            cmd = cmd[1:]
        elif cmd == "/cercanias":
            msg = (
                f"{msg}.\n\n<b>Ejemplo</b>:\n- /cercanias <code>atocha</code>"
            )
            cmd = "cerc"
        else:
            if cmd == "/bici":
                msg = (
                    f"{msg} o número.\n\n<b>Ejemplos</b>:\n- /bici "
                    f"<code>casal</code>\n- /bici <code>77</code>"
                )
                cmd = cmd[1:]
            elif cmd == "/emt":
                msg = (
                    f"{msg} o número.\n\n<b>Ejemplos</b>:\n- /emt "
                    f"<code>aluche</code>\n- /emt <code>658</code>"
                )
                cmd = cmd[1:]
            else:
                msg = (
                    f"{msg} o número.\n\n<b>Ejemplos</b>:\n- /interurbano "
                    f"<code>aluche</code>\n- /interurbano <code>10866"
                    f"</code>"
                )
                cmd = "urb"
            if context.args and ut.is_int(context.args[0]):
                match, index = ut.stopnumber_match(cmd, context.args[0])
                if match:
                    gui.bus_time(update, cmd, index)
                    return
        if context.args:
            msg = "Estas paradas encajan con tu búsqueda"
            suggs = ut.stopname_matches(cmd, context.args)
            if not suggs:
                msg = "No existen paradas con ese criterio"
        ut.send(update, msg, reply_markup=gui.markup(suggs))


async def favorites(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await gui.favorites_menu(update)


async def rename(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await gui.rename_menu(update)


async def bot_help(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await tg_utils.send(update, HELP)


async def donate(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        await tg_utils.send(
            update,
            "Puedes comprarme un café en https://ko-fi.com/zuzumebachi 😊",
        )


async def suggest(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        if user_id not in ut.STATE:
            ut.STATE[user_id] = ("suggest",)
        await tg_utils.send(
            update,
            "Dime qué debería mejorar o añadir al bot, haré lo posible "
            "por implementarlo.",
        )


async def report(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        if user_id not in ut.STATE:
            ut.STATE[user_id] = ("report",)
        await tg_utils.send(
            update,
            "Por favor, indícame el problema y los pasos para reproducirlo.",
        )


async def text(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    elif user_id in ut.STATE:
        if ut.STATE[user_id][0] in ["suggest", "report"]:
            word = "de la sugerencia"
            word2 = "Suggestion"
            if ut.STATE[user_id][0] == "report":
                word = "del informe"
                word2 = "Report"
            msg = f"He tomado nota {word}. Gracias."
            await tg_utils.send_bot(
                update, ut.admin("id"), f"{word2}: {update.message.text}"
            )
            ut.store_message(
                update.message.text, rep=ut.STATE[user_id][0] == "report"
            )
            await tg_utils.send(update, msg)
        else:
            transport, index = ut.STATE[user_id][1]
            stop, stop_id = ut.transport_info(transport, index)
            db.rename_favorite(
                user_id, transport, stop_id, update.message.text
            )
            await tg_utils.send(
                update,
                f"El nombre de la estación/parada '{stop}' "
                f"ahora será '{update.message.text}'",
            )
        del ut.STATE[user_id]


async def remove(update: Update, _: bot.CustomContext) -> None:
    user_id = tg_utils.uid(update)
    if user_id is None:
        return

    if not database.cached(user_id):
        await tg_utils.not_started(update)
    else:
        database.del_data(user_id)
        msg = (
            "Es una pena verte marchar 😢. "
            "He borrado toda la información que tenía sobre ti."
        )
        await tg_utils.send(update, msg)


async def privacy(update: Update, _: bot.CustomContext) -> None:
    await tg_utils.send(
        update,
        "This bot collects and stores the <code>USER ID</code> "
        "to function correctly. The <code>USER ID</code> is used exclusively "
        "for storing user's favorite stations. It is not used for any other "
        "purposes. For those interested in auditing the bot's code, the "
        "source code is available at: "
        "https://github.com/scmanjarrez/CRTM-Telegram-Bot. "
        "If you do not consent to this policy, you may use the /stop command "
        "to have your information removed from the bot's records.",
    )


async def store_message(text, rep=False):
    file = "suggestions.txt"
    if rep:
        file = "reports.txt"
    with open(file, "a") as f:
        f.write(f"{text}\n\n")
