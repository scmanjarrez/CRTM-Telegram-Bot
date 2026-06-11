def main_menu(update):
    _answer(update)
    kb = [
        button(
            [
                ("🌤 Tiempo 🌤", "weather_menu"),
                ("🚲 bicimad 🚲", "bus_menu_bici"),
            ]
        ),
        button(
            [
                ("🚇 Metro 🚇", "train_menu_metro"),
                ("🚆 Cercanías 🚆", "train_menu_cerc"),
            ]
        ),
        button(
            [
                ("🚎 EMT 🚎", "bus_menu_emt"),
                ("🚌 Interurbano 🚌", "bus_menu_urb"),
            ]
        ),
        button([("❤️ Favoritos ❤️", "favorites_menu")]),
    ]
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "Menú", reply_markup=InlineKeyboardMarkup(kb))


# weather_menu
def weather_menu(update):
    msg = ut.text_weather()
    _answer(update)
    kb = [
        button([("🔃 Actualizar 🔃", "weather_menu")]),
        button([("« Menú", "main_menu")]),
    ]
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "".join(msg), reply_markup=InlineKeyboardMarkup(kb))


# train_menu_<transport> -> line_menu_<transport>_<line>
def train_menu(update, transport):
    _answer(update)
    keys = list(ut.DATA["proc"][transport]["lines"].keys())
    kb = []
    sort_fn = ut.sort_lines
    if transport == "cerc":
        sort_fn = ut.sort_cerc_lines
    for lines in list(ut.chunk(sorted(keys, key=sort_fn))):
        kb.append(
            button([(line, f"line_menu_{transport}_{line}") for line in lines])
        )
    kb.append(button([("A-Z", f"line_menu_{transport}_A-Z")]))
    kb.append(button([("« Menú", "main_menu")]))
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    transl = "Metro"
    if transport == "cerc":
        transl = "Cercanías"
    resp(
        update,
        f"Líneas de {transl}",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# line_menu_<transport>_<line> -> station_menu_<transport>_<line>_<letter>
def train_line_menu(update, transport, line):
    _answer(update)
    if line == "A-Z":
        keys = sorted(list(ut.DATA["proc"][transport]["stops"].keys()))
    else:
        keys = list(ut.DATA["proc"][transport]["lines"][line].keys())
    kb = []
    for letters in ut.chunk(sorted(keys)):
        kb.append(
            button(
                [
                    (
                        letter,
                        f"station_menu_{transport}_{line}_{letter}",
                    )
                    for letter in letters
                ]
            )
        )
    kb.append(
        button(
            [
                ("« Líneas", f"train_menu_{transport}"),
                ("« Menú", "main_menu"),
            ]
        )
    )
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(
        update,
        f"Estaciones de la Línea {line}",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# station_menu_<transport>_<line>_<letter> ->
# time_train_<transport>_<line>_<letter>_<index>
def train_station_menu(update, transport, line, letter):
    _answer(update)
    if line == "A-Z":
        idxs = ut.DATA["proc"][transport]["stops"][letter]
    else:
        idxs = ut.DATA["proc"][transport]["lines"][line][letter]
    kb = []
    stations = {}
    for idx in idxs:
        stop, _ = ut.transport_info(transport, idx)
        stations[stop] = idx
    kb = [
        button([(stop, f"time_train_{transport}_{line}_{letter}_{idx}")])
        for stop, idx in sorted(stations.items())
    ]
    kb.append(
        button(
            [
                (f"« Línea {line}", f"line_menu_{transport}_{line}"),
                ("« Líneas", f"train_menu_{transport}"),
                ("« Menú", "main_menu"),
            ]
        )
    )
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(
        update,
        f"Estaciones de la Línea {line} ({letter})",
        reply_markup=InlineKeyboardMarkup(kb),
    )

# bus_menu_<transport>
def bus_menu(update, transport):
    _answer(update)
    kb = []
    kb.append(button([("« Menú", "main_menu")]))
    msg = "Envía el nombre o número de la parada al comando"
    if transport == "bici":
        msg = (
            "Envía el nombre o número de la parada al comando /bici.\n\n"
            "<b>Ejemplos</b>:\n- /bici <code>casal</code>\n"
            "- /bici <code>77</code>"
        )
    elif transport == "emt":
        msg = (
            f"{msg} /emt.\n\n"
            f"<b>Ejemplos</b>:\n- /emt <code>aluche</code>\n"
            f"- /emt <code>658</code>"
        )
    else:
        msg = (
            f"{msg} /interurbano.\n\n"
            f"<b>Ejemplos</b>:\n- /interurbano <code>aluche</code>\n"
            f"- /interurbano <code>10866</code>"
        )
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, msg, reply_markup=InlineKeyboardMarkup(kb))


# favorites_menu
def favorites_menu(update):
    favorites = db.favorites(ut.uid(update))
    _answer(update)
    msg = "No tienes paradas/estaciones en guardadas en favoritos"
    kb = []
    if favorites:
        msg = "Estas son tus paradas/estaciones en favoritos"
        for transport, stop_id, stop in favorites:
            try:
                index = ut.index(transport, stop_id)
            except KeyError:
                continue
            else:
                kb.append(
                    button(
                        [
                            (
                                f"{transport}: {stop}",
                                f"time_fav_{transport}_{index}",
                            )
                        ]
                    )
                )
    kb.append(button([("« Menú", "main_menu")]))
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, msg, reply_markup=InlineKeyboardMarkup(kb))


# time_fav_<transport>_<index>
def time_favorite_menu(update, transport, index):
    kb = []
    msg, _ = ut.text_transport(transport, index)
    _answer(update)
    add_upd_button(kb, f"time_fav_{transport}_{index}")
    kb.append(
        button(
            [
                ("« Favoritos", "favorites_menu"),
                ("« Menú", "main_menu"),
            ]
        )
    )
    uid = ut.uid(update)
    kb.append(
        button(
            [
                (
                    "💔 Eliminar de Favoritos 💔",
                    f"unfav_{uid}_{transport}_{index}",
                )
            ]
        )
    )
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "".join(msg), reply_markup=InlineKeyboardMarkup(kb))


def rename_menu(update):
    favorites = db.favorites(ut.uid(update))
    _answer(update)
    msg = "No tienes estaciones/paradas en guardadas en favoritos"
    kb = []
    if favorites:
        msg = "Indícame la estación/parada que quieras renombrar"
        for transport, stop_id, stop in favorites:
            index = ut.index(transport, stop_id)
            kb.append(
                button(
                    [
                        (
                            f"{transport}: {stop}",
                            f"rename_fav_{transport}_{index}",
                        )
                    ]
                )
            )
    kb.append(button([("« Menú", "main_menu")]))
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, msg, reply_markup=InlineKeyboardMarkup(kb))

