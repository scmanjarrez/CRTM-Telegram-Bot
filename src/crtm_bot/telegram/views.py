#!/usr/bin/env python3

# SPDX-License-Identifier: MIT

# Copyright (c) 2022-2025 scmanjarrez. All rights reserved.
# This work is licensed under the terms of the MIT license.


# time_train_<transport>_<line>_<letter>_<index>
def train_time(update, transport, line, letter, index):
    kb = []
    msg, stop_id = ut.text_transport(transport, index)
    _answer(update)
    add_upd_button(kb, f"time_train_{transport}_{line}_{letter}_{index}")
    kb.append(
        button(
            [
                (
                    "« Estaciones",
                    f"station_menu_{transport}_{line}_{letter}",
                ),
                (f"« Línea {line}", f"line_menu_{transport}_{line}"),
                ("« Líneas", f"train_menu_{transport}"),
                ("« Menú", "main_menu"),
            ]
        )
    )
    add_fav_button(kb, update, transport, index, stop_id)
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "".join(msg), reply_markup=InlineKeyboardMarkup(kb))


# time_bus_<transport>_<index>
def bus_time(update, transport, index):
    kb = []
    msg, stop_id = ut.text_transport(transport, index)
    _answer(update)
    add_upd_button(kb, f"time_bus_{transport}_{index}")
    add_fav_button(kb, update, transport, index, stop_id)
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "".join(msg), reply_markup=InlineKeyboardMarkup(kb))


# time_cli_<transport>_<index>
def cli_time(update, transport, index):
    kb = []
    msg, stop_id = ut.text_transport(transport, index)
    _answer(update)
    add_upd_button(kb, f"time_cli_{transport}_{index}")
    add_fav_button(kb, update, transport, index, stop_id)
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(update, "".join(msg), reply_markup=InlineKeyboardMarkup(kb))


# fav_<uid>_<transport>_<index>
def add_favorite(update, uid, transport, index):
    stop, stop_id = ut.transport_info(transport, index)
    db.add_favorite(uid, transport, stop_id, stop)
    message = update.callback_query.message
    text = ut.reformat(message.text)
    ut.edit(
        update,
        text,
        reply_markup=InlineKeyboardMarkup(
            message.reply_markup.inline_keyboard[:-1]
        ),
    )


# unfav_<uid>_<transport>_<index>
def del_favorite(update, uid, transport, index):
    _, stop_id = ut.transport_info(transport, index)
    db.del_favorite(uid, transport, stop_id)
    favorites_menu(update)


# rename_fav_<transport>_<index>
def rename_favorite(update, transport, index):
    uid = ut.uid(update)
    ut.STATE[uid] = ("rename", (transport, index))
    resp = ut.send
    if update.callback_query is not None:
        resp = ut.edit
    resp(
        update,
        "De acuerdo, indícame el nuevo nombre de la estación/parada",
        reply_markup=None,
    )


# def _debug_request(req):
#     print(req.request.url, req.request.body, req.request.headers)
