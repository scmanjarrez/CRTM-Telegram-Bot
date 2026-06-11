from telegram import Update

from crtm_bot import database
from crtm_bot.telegram import bot, inline
from crtm_bot.telegram import utils as tg_utils


async def button_handler(update: Update, context: bot.CustomContext) -> None:
    query = update.callback_query
    if query is not None and query.data is not None:
        if query.inline_message_id is not None:
            await inline.edit_text(
                update, context, query.inline_message_id, query.data
            )
        else:
            user_id = tg_utils.uid(update)
            if user_id is None:
                return

            if not database.cached(user_id):
                tg_utils.not_started_gui(update)
            else:
                parts = query.data.split("_")
                match parts:
                    case ["main", "menu"]:
                        gui.main_menu(update)
                    case "weather_menu":
                        gui.weather_menu(update)
                    case "favorites_menu":
                        gui.favorites_menu(update)
                    case ["train", "menu", transport]:
                        gui.train_menu(update, transport)
                    case ["line", "menu", transport, line]:
                        gui.train_line_menu(update, transport, line)
                    case ["station", "menu", transport, line, letter]:
                        gui.train_station_menu(update, transport, line, letter)
                    case ["time", "train", transport, line, letter, index]:
                        gui.train_time(update, transport, line, letter, index)
                    case ["bus", "menu", transport]:
                        gui.bus_menu(update, transport)
                    case ["time", "bus", transport, index]:
                        gui.bus_time(update, transport, index)
                    case ["time", "cli", transport, index]:
                        gui.cli_time(update, transport, index)
                    case ["fav", user_id, transport, index]:
                        gui.add_favorite(update, user_id, transport, index)
                    case ["unfav", user_id, transport, index]:
                        gui.del_favorite(update, user_id, transport, index)
                    case ["time_fav", user_id, transport, index]:
                        gui.time_favorite_menu(
                            update, user_id, transport, index
                        )
                    case ["rename_fav", user_id, transport, index]:
                        gui.rename_favorite(update, user_id, transport, index)
