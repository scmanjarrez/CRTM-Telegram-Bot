# SPDX-License-Identifier: MIT

# Copyright (c) 2022-2025 scmanjarrez. All rights reserved.
# This work is licensed under the terms of the MIT license.

import sqlite3 as sql
from contextlib import closing

# import crtm.utils as ut


def setup_db():
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    uid INTEGER PRIMARY KEY
                );

                CREATE TABLE IF NOT EXISTS transports (
                    type TEXT,
                    PRIMARY KEY (type)
                );

                CREATE TABLE IF NOT EXISTS favorites (
                    uid INTEGER,
                    type TEXT,
                    stop_id TEXT,
                    stop TEXT,
                    FOREIGN KEY (uid) REFERENCES users(uid),
                    FOREIGN KEY (type) REFERENCES transports(type),
                    PRIMARY KEY (uid, type, stop_id)
                );
                """
            )


def cached(user_id: int) -> bool:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "SELECT EXISTS (SELECT 1 FROM users WHERE uid = ?)",
                [user_id],
            )
            return bool(cur.fetchone()[0])


def add_user(user_id: int) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute("INSERT INTO users (uid) VALUES (?)", [user_id])
            db.commit()


def del_user(user_id: int) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute("DELETE FROM users WHERE uid = ?", [user_id])
            db.commit()


def favorites(user_id: int) -> list[tuple[str, str, str]]:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "SELECT type, stop_id, stop FROM favorites WHERE uid = ?",
                [user_id],
            )
            return cur.fetchall()


def favorite_cached(user_id: int, transport: str, stop_id: str) -> bool:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "SELECT EXISTS ("
                "SELECT 1 "
                "FROM favorites "
                "WHERE uid = ? AND type = ? AND stop_id = ?"
                ")",
                [user_id, transport, stop_id],
            )
            return bool(cur.fetchone()[0])


def add_favorite(
    user_id: int, transport: str, stop_id: str, stop: str
) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "INSERT OR IGNORE INTO transports (type) VALUES (?)",
                [transport],
            )
            cur.execute(
                "INSERT OR IGNORE INTO favorites "
                "(uid, type, stop_id, stop) "
                "VALUES (?, ?, ?, ?)",
                [user_id, transport, stop_id, stop],
            )
            db.commit()


def rename_favorite(
    user_id: int, transport: str, stop_id: str, stop: str
) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "UPDATE favorites "
                "SET stop = ? "
                "WHERE uid = ? AND type = ? AND stop_id = ?",
                [stop, user_id, transport, stop_id],
            )
            db.commit()


def del_favorite(user_id: int, transport: str, stop_id: str) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute(
                "DELETE FROM favorites "
                "WHERE uid = ? AND type = ? AND stop_id = ?",
                [user_id, transport, stop_id],
            )
            db.commit()


def del_data(user_id: int) -> None:
    with closing(sql.connect(ut.FILES["db"])) as db:
        with closing(db.cursor()) as cur:
            cur.execute("DELETE FROM favorites WHERE uid = ?", [user_id])
            cur.execute("DELETE FROM users WHERE uid = ?", [user_id])
            db.commit()
