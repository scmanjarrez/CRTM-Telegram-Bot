"""Generate a signed Telegram Web App initData for development.

Builds a development Telegram user, signs it with the bot token from the
configuration and prints the URL-encoded initData. The output can be used
as VITE_MOCK_INIT_DATA or as 'Authorization: tma <initData>' header.

By default the development user is the first admin of the configuration.
Use --write-env to store the initData in the webapp env file and
--register to create the user in the database when it is missing.
"""

import argparse
import asyncio
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path
from typing import Final
from urllib.parse import urlencode

from crtm_bot.db.repository import CRTMDatabase
from crtm_bot.settings import AppConfig, load_config
from crtm_bot.web.auth import InitDataError, validate_init_data

_QUERY_ID: Final[str] = "dev"
_DEV_SIGNATURE: Final[str] = "dev" + "A" * 83
"""Fixed base64url signature field for development initData.

Telegram always sends a 'signature' field; @tma.js/sdk rejects initData
without it. The value is included in the data check string like Telegram
does, and the backend only excludes 'hash'.
"""
_ENV_KEY: Final[str] = "VITE_MOCK_INIT_DATA"
_DEFAULT_ENV_FILE: Final[Path] = (
    Path(__file__).resolve().parents[1] / "webapp" / ".env.local"
)


class _Args(argparse.Namespace):
    """Typed command-line arguments for the initData generator.

    Attributes:
        user_id: Telegram user identifier, or None for the first admin.
        first_name: First name of the development user.
        lang: Language code of the development user.
        check: Whether to validate the generated initData.
        write_env: Env file to update instead of printing, or None.
        register: Whether to create the user in the database if missing.
    """

    user_id: int | None
    first_name: str
    lang: str
    check: bool
    write_env: Path | None
    register: bool


def build_init_data(
    user_id: int,
    first_name: str,
    lang: str,
    bot_token: str,
    auth_date: int,
) -> str:
    """Build a signed initData string for a development user.

    Uses the same HMAC-SHA256 scheme that validate_init_data checks,
    with a secret key derived from the bot token under 'WebAppData'.

    Args:
        user_id: Telegram user identifier to embed in the payload.
        first_name: First name of the development user.
        lang: Language code of the development user.
        bot_token: Bot token used to derive the signing secret.
        auth_date: Unix timestamp to embed as 'auth_date'.

    Returns:
        The URL-encoded initData string including the 'hash' field.
    """
    user = json.dumps(
        {"id": user_id, "first_name": first_name, "language_code": lang},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    fields: dict[str, str] = {
        "auth_date": str(auth_date),
        "query_id": _QUERY_ID,
        "signature": _DEV_SIGNATURE,
        "user": user,
    }
    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(fields.items())
    )
    secret = hmac.new(
        b"WebAppData",
        bot_token.encode(),
        hashlib.sha256,
    ).digest()
    digest = hmac.new(
        secret,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()
    signed: dict[str, str] = {**fields, "hash": digest}
    return urlencode(signed)


def _parse_args(argv: list[str] | None) -> _Args:
    """Parse command-line arguments into a typed namespace.

    Args:
        argv: Argument list to parse, or None to use sys.argv.

    Returns:
        The parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description="Generate a signed Telegram Web App initData.",
    )
    parser.add_argument(
        "--user-id",
        type=int,
        default=None,
        help="Telegram user identifier (default: first admin_ids entry).",
    )
    parser.add_argument(
        "--first-name",
        default="Dev",
        help="First name of the development user (default: Dev).",
    )
    parser.add_argument(
        "--lang",
        default="es",
        help="Language code of the development user (default: es).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate the generated initData and exit 1 on failure.",
    )
    parser.add_argument(
        "--write-env",
        nargs="?",
        type=Path,
        const=_DEFAULT_ENV_FILE,
        default=None,
        metavar="PATH",
        help="Store VITE_MOCK_INIT_DATA in PATH instead of printing it "
        "(default PATH: webapp/.env.local).",
    )
    parser.add_argument(
        "--register",
        action="store_true",
        help="Create the user in the database if it does not exist.",
    )
    return parser.parse_args(argv, namespace=_Args())


def _resolve_user_id(requested: int | None, cfg: AppConfig) -> int:
    """Return the requested user identifier or the first admin one.

    Args:
        requested: User identifier given on the command line, if any.
        cfg: Loaded application configuration.

    Returns:
        The user identifier to embed in the initData.

    Raises:
        ValueError: If no user was requested and admin_ids is empty.
    """
    if requested is not None:
        return requested
    if not cfg.telegram.admin_ids:
        msg = "Falta --user-id y telegram.admin_ids está vacío."
        raise ValueError(msg)
    return cfg.telegram.admin_ids[0]


def write_env_value(path: Path, raw: str) -> None:
    """Set the mock initData line in an env file, keeping other lines.

    Replaces the first 'VITE_MOCK_INIT_DATA=' line, drops any duplicate
    of it and appends the line when it is missing. The file and its
    parent directory are created when they do not exist.

    Args:
        path: Env file to create or update.
        raw: URL-encoded initData to store.
    """
    prefix = f"{_ENV_KEY}="
    new_line = f"{prefix}{raw}"
    old_lines: list[str] = []
    if path.exists():
        old_lines = path.read_text(encoding="utf-8").splitlines()
    lines: list[str] = []
    placed = False
    for line in old_lines:
        if not line.startswith(prefix):
            lines.append(line)
        elif not placed:
            lines.append(new_line)
            placed = True
    if not placed:
        lines.append(new_line)
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text("\n".join(lines) + "\n", encoding="utf-8")


async def register_user(db_path: Path, user_id: int) -> bool:
    """Create the user in the database when it is not registered yet.

    Args:
        db_path: Path to the SQLite database file.
        user_id: Telegram user identifier to register.

    Returns:
        True if the user was created, False if it already existed.
    """
    db = CRTMDatabase(db_path)
    try:
        await db.setup()
        if await db.user_exists(user_id):
            return False
        await db.add_user(user_id)
        return True
    finally:
        await db.dispose()


def main(argv: list[str] | None = None) -> int:
    """Generate, optionally self-check, register and store an initData.

    Loads the bot token from the configuration and never prints it. The
    signed initData is printed on stdout unless --write-env is given.

    Args:
        argv: Argument list to parse, or None to use sys.argv.

    Returns:
        Process exit code: 0 on success, 1 on a failed self-check or an
        unresolvable user identifier.
    """
    args = _parse_args(argv)
    cfg = load_config()
    try:
        user_id = _resolve_user_id(args.user_id, cfg)
    except ValueError as err:
        sys.stderr.write(f"{err}\n")
        return 1
    now = int(time.time())
    raw = build_init_data(
        user_id,
        args.first_name,
        args.lang,
        cfg.telegram.token,
        now,
    )
    if args.check:
        try:
            validate_init_data(
                raw,
                cfg.telegram.token,
                cfg.webapp.init_data_max_age,
                now,
            )
        except InitDataError as err:
            sys.stderr.write(f"Autocomprobacion fallida: {err}\n")
            return 1
        sys.stderr.write("Autocomprobacion OK.\n")
    if args.register:
        created = asyncio.run(
            register_user(cfg.paths.database_file, user_id),
        )
        state = "registrado" if created else "ya estaba registrado"
        sys.stderr.write(f"Usuario {user_id} {state}.\n")
    if args.write_env is not None:
        write_env_value(args.write_env, raw)
        hours = cfg.webapp.init_data_max_age / 3600
        sys.stdout.write(
            f"Escrito en {args.write_env}; válido {hours:g} h\n",
        )
        return 0
    sys.stdout.write(f"{raw}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
