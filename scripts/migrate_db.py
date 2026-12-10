"""Migra crtm.db al esquema nuevo."""

import argparse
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
SELECT_USERS = "SELECT user_id FROM users"
SELECT_TRANSPORTS = "SELECT transport_id FROM transports"
SELECT_FAVORITES = "SELECT user_id, transport_id, stop_id FROM favorites"


class MigrationError(Exception):
    """Error que impide completar la migración de forma segura."""


class CliArgs(argparse.Namespace):
    """Argumentos de línea de comandos del script.

    Attributes:
        src: Ruta de la base de datos antigua (solo lectura).
        dst: Ruta de la base de datos nueva a crear.
    """

    src: Path = Path()
    dst: Path = Path()


@dataclass(slots=True, frozen=True)
class LegacyData:
    """Filas extraídas de la base de datos antigua.

    Attributes:
        users: Identificadores de usuario (uid).
        transports: Tipos de transporte (type).
        favorites: Favoritos como tuplas (uid, type, stop_id, stop).
    """

    users: Sequence[int]
    transports: Sequence[str]
    favorites: Sequence[tuple[int, str, str, str]]


@dataclass(slots=True, frozen=True)
class Counts:
    """Recuento de filas de cada tabla migrada.

    Attributes:
        users: Número de filas en la tabla users.
        transports: Número de filas en la tabla transports.
        favorites: Número de filas en la tabla favorites.
    """

    users: int
    transports: int
    favorites: int


def _echo(msg: str) -> None:
    """Escribir un mensaje en la salida estándar.

    Args:
        msg: Texto a escribir.
    """
    _ = sys.stdout.write(msg)


def parse_args(argv: Sequence[str] | None) -> CliArgs:
    """Parsear los argumentos de línea de comandos.

    Args:
        argv: Argumentos a parsear, o None para usar sys.argv.

    Returns:
        Los argumentos con las rutas de origen y destino.
    """
    parser = argparse.ArgumentParser(
        description="Migra crtm.db del esquema antiguo al nuevo.",
    )
    _ = parser.add_argument(
        "src", type=Path, help="BD antigua (solo lectura)."
    )
    _ = parser.add_argument("dst", type=Path, help="BD nueva a crear.")
    return parser.parse_args(argv, namespace=CliArgs())


def check_paths(src: Path, dst: Path) -> None:
    """Comprobar que el origen existe y el destino no.

    Args:
        src: Ruta de la base de datos antigua.
        dst: Ruta de la base de datos nueva.

    Raises:
        MigrationError: Si el origen no existe o el destino ya existe.
    """
    if not src.is_file():
        msg = f"No existe el origen: {src}"
        raise MigrationError(msg)
    if dst.exists():
        msg = f"El destino ya existe: {dst}"
        raise MigrationError(msg)


def open_source(src: Path) -> sqlite3.Connection:
    """Abrir la base de datos antigua en modo solo lectura.

    Args:
        src: Ruta de la base de datos antigua.

    Returns:
        Conexión sqlite3 de solo lectura.
    """
    return sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True)


def is_legacy_schema(conn: sqlite3.Connection) -> bool:
    """Comprobar si la base de datos tiene el esquema antiguo.

    Args:
        conn: Conexión sqlite3 a la base de datos origen.

    Returns:
        True si la tabla users tiene la columna uid.
    """
    columns: list[tuple[int, str, str, int, object, int]] = conn.execute(
        "PRAGMA table_info(users)"
    ).fetchall()
    return "uid" in {column[1] for column in columns}


def read_legacy(conn: sqlite3.Connection) -> LegacyData:
    """Leer todas las filas relevantes del esquema antiguo.

    Args:
        conn: Conexión sqlite3 a la base de datos origen.

    Returns:
        Los datos de users, transports y favorites.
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
    return LegacyData(
        users=[uid for (uid,) in user_rows],
        transports=[kind for (kind,) in transport_rows],
        favorites=favorite_rows,
    )


def _enable_foreign_keys(
    dbapi_conn: sqlite3.Connection, _record: object
) -> None:
    """Activar las claves foráneas en cada conexión nueva.

    Args:
        dbapi_conn: Conexión DBAPI recién creada.
        _record: Registro de conexión de SQLAlchemy (no utilizado).
    """
    cursor = dbapi_conn.cursor()
    _ = cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_target(dst: Path) -> Engine:
    """Crear la base de datos nueva con el esquema actual.

    Args:
        dst: Ruta de la base de datos nueva.

    Returns:
        Engine SQLAlchemy conectado a la base de datos nueva.
    """
    engine = create_engine(f"sqlite:///{dst}")
    event.listen(engine, "connect", _enable_foreign_keys)
    Base.metadata.create_all(engine)
    return engine


def insert_data(conn: Connection, data: LegacyData) -> Counts:
    """Insertar los datos antiguos en la base de datos nueva.

    Los usuarios y transportes referenciados por favoritos que no existen
    en sus tablas se insertan igualmente para no romper las claves foráneas.

    Args:
        conn: Conexión SQLAlchemy dentro de una transacción.
        data: Datos extraídos de la base de datos antigua.

    Returns:
        Recuento esperado de filas tras la migración.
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
                f"usuarios={implicit_users}",
                f"transportes={implicit_transports}",
            ]
        )
        _echo(f"Añadidos implícitamente: {detail}\n")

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
    """Contar las filas devueltas por una consulta.

    Args:
        conn: Conexión SQLAlchemy a la base de datos nueva.
        query: Consulta SELECT cuyas filas se cuentan.

    Returns:
        Número de filas devueltas por la consulta.
    """
    return len(conn.execute(text(query)).all())


def count_rows(conn: Connection) -> Counts:
    """Contar las filas de las tres tablas migradas.

    Args:
        conn: Conexión SQLAlchemy a la base de datos nueva.

    Returns:
        Recuento actual de users, transports y favorites.
    """
    return Counts(
        users=_count(conn, SELECT_USERS),
        transports=_count(conn, SELECT_TRANSPORTS),
        favorites=_count(conn, SELECT_FAVORITES),
    )


def _format_counts(counts: Counts) -> str:
    """Formatear los recuentos de una tabla en una sola línea.

    Args:
        counts: Recuentos a formatear.

    Returns:
        Texto con el recuento de cada tabla separado por comas.
    """
    return ", ".join(
        [
            f"users={counts.users}",
            f"transports={counts.transports}",
            f"favorites={counts.favorites}",
        ]
    )


def migrate_data(engine: Engine, data: LegacyData) -> None:
    """Insertar los datos en una transacción y verificar los recuentos.

    Args:
        engine: Engine de la base de datos nueva.
        data: Datos extraídos de la base de datos antigua.

    Raises:
        MigrationError: Si los recuentos origen y destino no coinciden.
    """
    with engine.begin() as conn:
        expected = insert_data(conn, data)
        actual = count_rows(conn)
        origin = _format_counts(expected)
        target = _format_counts(actual)
        _echo(f"Origen: {origin} | Destino: {target}\n")
        if actual != expected:
            msg = "Los recuentos origen y destino no coinciden."
            raise MigrationError(msg)


def migrate(src: Path, dst: Path) -> None:
    """Migrar la base de datos antigua a la nueva.

    Args:
        src: Ruta de la base de datos antigua (no se modifica).
        dst: Ruta de la base de datos nueva a crear.

    Raises:
        MigrationError: Si la migración no puede completarse.
    """
    check_paths(src, dst)
    with closing(open_source(src)) as src_conn:
        if not is_legacy_schema(src_conn):
            msg = f"El origen no tiene el esquema antiguo: {src}"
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
    """Ejecutar la migración desde la línea de comandos.

    Args:
        argv: Argumentos a parsear, o None para usar sys.argv.

    Returns:
        Código de salida: 0 si la migración es correcta, 1 si falla.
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
