"""Migrate crtm.db to the new schema."""

import argparse
import re
import sqlite3
import sys
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from crtm_bot.db.models import Base

INSERT_USER = "INSERT OR IGNORE INTO users (user_id) VALUES (:uid)"
INSERT_TRANSPORT = """
    INSERT OR IGNORE INTO transports (transport_id)
    VALUES (:transport_id)
"""
INSERT_FAVORITE = """
    INSERT OR IGNORE INTO favorites (user_id, transport_id, stop_id, alias)
    VALUES (:uid, :transport_id, :stop_id, :alias)
"""
LEGACY_TRANSPORTS = {"cerc": "cercanias", "urb": "interurbanos"}
"""Legacy transport identifiers that were renamed."""

TRAILING_NUMBER = re.compile(r"(\d+)$")

SELECT_USERS = "SELECT user_id FROM users"
SELECT_TRANSPORTS = "SELECT transport_id FROM transports"
SELECT_FAVORITES = "SELECT user_id, transport_id, stop_id FROM favorites"


class MigrationError(Exception):
    """Error that prevents completing the migration safely."""


class CliArgs(argparse.Namespace):
    """Command-line arguments of the script.

    Attributes:
        src: Path to the legacy database (read-only).
        dst: Path to the new database to create.
    """

    src: Path = Path()
    dst: Path = Path()


@dataclass(slots=True, frozen=True)
class LegacyData:
    """Rows extracted from the legacy database.

    Attributes:
        users: User identifiers (uid).
        transports: Transport types (type).
        favorites: Favorites as tuples (uid, type, stop_id, stop).
    """

    users: Sequence[int]
    transports: Sequence[str]
    favorites: Sequence[tuple[int, str, str, str]]


@dataclass(slots=True, frozen=True)
class Counts:
    """Row count of each migrated table.

    Attributes:
        users: Number of rows in the users table.
        transports: Number of rows in the transports table.
        favorites: Number of rows in the favorites table.
    """

    users: int
    transports: int
    favorites: int


def _echo(msg: str) -> None:
    """Write a message to standard output.

    Args:
        msg: Text to write.
    """
    _ = sys.stdout.write(msg)


def parse_args(argv: Sequence[str] | None) -> CliArgs:
    """Parse the command-line arguments.

    Args:
        argv: Arguments to parse, or None to use sys.argv.

    Returns:
        The arguments with the source and destination paths.
    """
    parser = argparse.ArgumentParser(
        description="Migrate crtm.db from the legacy schema to the new one.",
    )
    _ = parser.add_argument("src", type=Path, help="Legacy DB (read-only).")
    _ = parser.add_argument("dst", type=Path, help="New DB to create.")
    return parser.parse_args(argv, namespace=CliArgs())


def check_paths(src: Path, dst: Path) -> None:
    """Check that the source exists and the destination does not.

    Args:
        src: Path to the legacy database.
        dst: Path to the new database.

    Raises:
        MigrationError: If the source does not exist or the destination
            already exists.
    """
    if not src.is_file():
        msg = f"Source does not exist: {src}"
        raise MigrationError(msg)
    if dst.exists():
        msg = f"Destination already exists: {dst}"
        raise MigrationError(msg)


def open_source(src: Path) -> sqlite3.Connection:
    """Open the legacy database in read-only mode.

    Args:
        src: Path to the legacy database.

    Returns:
        Read-only sqlite3 connection.
    """
    return sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True)


def is_legacy_schema(conn: sqlite3.Connection) -> bool:
    """Check whether the database has the legacy schema.

    Args:
        conn: sqlite3 connection to the source database.

    Returns:
        True if the users table has the uid column.
    """
    columns: list[tuple[int, str, str, int, object, int]] = conn.execute(
        "PRAGMA table_info(users)"
    ).fetchall()
    return "uid" in {column[1] for column in columns}


def normalize_transport(kind: str) -> str:
    """Map a legacy transport identifier to the current one.

    Args:
        kind: Transport identifier stored in the legacy database.

    Returns:
        The current identifier, or the same value if it did not change.
    """
    return LEGACY_TRANSPORTS.get(kind, kind)


def normalize_stop_id(stop_id: str) -> str:
    """Convert a legacy stop identifier to its numeric form.

    The legacy bot stored prefixed identifiers such as 'EMT_1433' or
    'CRTM_par_8_08791'; the catalog is keyed by the integer they end with.
    Identifiers that are already decimal or have no trailing number (such
    as BiciMAD ones) are returned unchanged.

    Args:
        stop_id: Stop identifier stored in the legacy database.

    Returns:
        The numeric identifier as text, or the original value.
    """
    if stop_id.isdecimal():
        return stop_id
    match = TRAILING_NUMBER.search(stop_id)
    return str(int(match.group(1))) if match else stop_id


def read_legacy(conn: sqlite3.Connection) -> LegacyData:
    """Read all relevant rows from the legacy schema.

    Args:
        conn: sqlite3 connection to the source database.

    Returns:
        The data from users, transports and favorites.
    """
    user_rows: list[tuple[int]] = conn.execute(
        "SELECT uid FROM users"
    ).fetchall()
    transport_rows: list[tuple[str]] = conn.execute(
        "SELECT type FROM transports"
    ).fetchall()
    favorite_rows: list[tuple[int, str, str, str]] = conn.execute(
        "SELECT uid, type, stop_id, stop FROM favorites"
    ).fetchall()
    unique: dict[tuple[int, str, str], tuple[int, str, str, str]] = {}
    for uid, kind, stop_id, stop in favorite_rows:
        key = (uid, normalize_transport(kind), normalize_stop_id(stop_id))
        _ = unique.setdefault(key, (*key, stop))
    favorites = list(unique.values())
    return LegacyData(
        users=[uid for (uid,) in user_rows],
        transports=[normalize_transport(kind) for (kind,) in transport_rows],
        favorites=favorites,
    )


def _enable_foreign_keys(
    dbapi_conn: sqlite3.Connection, _record: object
) -> None:
    """Enable foreign keys on every new connection.

    Args:
        dbapi_conn: Newly created DBAPI connection.
        _record: SQLAlchemy connection record (unused).
    """
    cursor = dbapi_conn.cursor()
    _ = cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_target(dst: Path) -> Engine:
    """Create the new database with the current schema.

    Args:
        dst: Path to the new database.

    Returns:
        SQLAlchemy Engine connected to the new database.
    """
    engine = create_engine(f"sqlite:///{dst}")
    event.listen(engine, "connect", _enable_foreign_keys)
    Base.metadata.create_all(engine)
    return engine


def insert_data(conn: Connection, data: LegacyData) -> Counts:
    """Insert the legacy data into the new database.

    Users and transports referenced by favorites that do not exist in their
    tables are inserted anyway so that foreign keys are not broken.

    Args:
        conn: SQLAlchemy connection within a transaction.
        data: Data extracted from the legacy database.

    Returns:
        Expected row count after the migration.
    """
    users = sorted({*data.users, *(fav[0] for fav in data.favorites)})
    transports = sorted(
        {*data.transports, *(fav[1] for fav in data.favorites)}
    )
    implicit_users = len(users) - len(set(data.users))
    implicit_transports = len(transports) - len(set(data.transports))
    if implicit_users or implicit_transports:
        detail = ", ".join(
            [
                f"users={implicit_users}",
                f"transports={implicit_transports}",
            ]
        )
        _echo(f"Implicitly added: {detail}\n")

    _ = conn.execute(text(INSERT_USER), [{"uid": uid} for uid in users])
    _ = conn.execute(
        text(INSERT_TRANSPORT),
        [{"transport_id": kind} for kind in transports],
    )
    _ = conn.execute(
        text(INSERT_FAVORITE),
        [
            {
                "uid": uid,
                "transport_id": kind,
                "stop_id": stop_id,
                "alias": stop,
            }
            for uid, kind, stop_id, stop in data.favorites
        ],
    )
    return Counts(
        users=len(users),
        transports=len(transports),
        favorites=len(data.favorites),
    )


def _count(conn: Connection, query: str) -> int:
    """Count the rows returned by a query.

    Args:
        conn: SQLAlchemy connection to the new database.
        query: SELECT query whose rows are counted.

    Returns:
        Number of rows returned by the query.
    """
    return len(conn.execute(text(query)).all())


def count_rows(conn: Connection) -> Counts:
    """Count the rows of the three migrated tables.

    Args:
        conn: SQLAlchemy connection to the new database.

    Returns:
        Current count of users, transports and favorites.
    """
    return Counts(
        users=_count(conn, SELECT_USERS),
        transports=_count(conn, SELECT_TRANSPORTS),
        favorites=_count(conn, SELECT_FAVORITES),
    )


def _format_counts(counts: Counts) -> str:
    """Format the counts of a table on a single line.

    Args:
        counts: Counts to format.

    Returns:
        Text with the count of each table separated by commas.
    """
    return ", ".join(
        [
            f"users={counts.users}",
            f"transports={counts.transports}",
            f"favorites={counts.favorites}",
        ]
    )


def migrate_data(engine: Engine, data: LegacyData) -> None:
    """Insert the data in a transaction and verify the counts.

    Args:
        engine: Engine of the new database.
        data: Data extracted from the legacy database.

    Raises:
        MigrationError: If the source and target counts do not match.
    """
    with engine.begin() as conn:
        expected = insert_data(conn, data)
        actual = count_rows(conn)
        origin = _format_counts(expected)
        target = _format_counts(actual)
        _echo(f"Origin: {origin} | Destination: {target}\n")
        if actual != expected:
            msg = "Source and target counts do not match."
            raise MigrationError(msg)


def migrate(src: Path, dst: Path) -> None:
    """Migrate the legacy database to the new one.

    Args:
        src: Path to the legacy database (not modified).
        dst: Path to the new database to create.

    Raises:
        MigrationError: If the migration cannot be completed.
    """
    check_paths(src, dst)
    with closing(open_source(src)) as src_conn:
        if not is_legacy_schema(src_conn):
            msg = f"Source does not have the legacy schema: {src}"
            raise MigrationError(msg)
        data = read_legacy(src_conn)

    engine = create_target(dst)
    try:
        migrate_data(engine, data)
    except (MigrationError, SQLAlchemyError):
        engine.dispose()
        dst.unlink(missing_ok=True)
        raise
    engine.dispose()


def main(argv: Sequence[str] | None = None) -> int:
    """Run the migration from the command line.

    Args:
        argv: Arguments to parse, or None to use sys.argv.

    Returns:
        Exit code: 0 if the migration succeeds, 1 if it fails.
    """
    args = parse_args(argv)
    try:
        migrate(args.src, args.dst)
    except (MigrationError, SQLAlchemyError, sqlite3.Error) as err:
        _ = sys.stderr.write(f"Error: {err}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
