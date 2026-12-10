"""Telegram Web App authentication for the JSON API."""

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Final
from urllib.parse import parse_qsl

from pydantic import BaseModel, Field
from starlette.requests import Request

from crtm_bot.web.http import ApiError, bot_data_of

_FUTURE_TOLERANCE_S: Final[int] = 60


@dataclass(slots=True, frozen=True)
class WebUser:
    """Telegram user authenticated through Web App initData.

    Attributes:
        id: Telegram user identifier.
        first_name: First name of the Telegram user.
        language_code: Language code reported by Telegram, if any.
    """

    id: int
    first_name: str
    language_code: str | None


class InitDataError(Exception):
    """Raised when Telegram Web App initData fails validation."""


class _InitDataUser(BaseModel):
    """Telegram user object embedded in the initData 'user' field.

    Attributes:
        id: Telegram user identifier.
        first_name: First name of the Telegram user.
        language_code: Language code reported by Telegram, if any.
    """

    id: int = Field(description="Telegram user identifier.")
    first_name: str = Field(description="First name of the Telegram user.")
    language_code: str | None = Field(
        default=None,
        description="Language code reported by Telegram, if any.",
    )


def validate_init_data(
    raw: str,
    bot_token: str,
    max_age_s: int,
    now: int,
) -> WebUser:
    """Validate Telegram Web App initData and extract the user.

    Checks the HMAC-SHA256 signature computed with a key derived from the
    bot token, then checks that 'auth_date' is recent and not in the
    future, and finally decodes the embedded 'user' object.

    Args:
        raw: Raw URL-encoded initData string sent by the Web App.
        bot_token: Telegram bot API token used to derive the secret key.
        max_age_s: Maximum accepted age of initData in seconds.
        now: Current Unix timestamp in seconds.

    Returns:
        The user identified by the initData.

    Raises:
        InitDataError: If the signature, the timestamp or the user
            object is missing or invalid.
    """
    fields = dict(parse_qsl(raw, keep_blank_values=True))
    received_hash = fields.pop("hash", None)
    if received_hash is None:
        msg = "initData sin campo hash."
        raise InitDataError(msg)

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(fields.items())
    )
    secret = hmac.new(
        b"WebAppData",
        bot_token.encode(),
        hashlib.sha256,
    ).digest()
    calculated = hmac.new(
        secret,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        msg = "Firma de initData no valida."
        raise InitDataError(msg)

    try:
        auth_date = int(fields["auth_date"])
    except (KeyError, ValueError) as err:
        msg = "initData con auth_date no valido."
        raise InitDataError(msg) from err
    age = now - auth_date
    if age > max_age_s:
        msg = "initData caducado."
        raise InitDataError(msg)
    if age < -_FUTURE_TOLERANCE_S:
        msg = "initData con fecha futura."
        raise InitDataError(msg)

    try:
        telegram_user = _InitDataUser.model_validate_json(fields["user"])
    except (KeyError, ValueError) as err:
        msg = "initData con usuario no valido."
        raise InitDataError(msg) from err
    return WebUser(
        id=telegram_user.id,
        first_name=telegram_user.first_name,
        language_code=telegram_user.language_code,
    )


async def require_user(request: Request) -> WebUser:
    """Authenticate the request and ensure the user has started the bot.

    Reads the 'Authorization: tma <initData>' header, validates it with
    the bot token and checks that the user is registered in the database.

    Args:
        request: Incoming HTTP request.

    Returns:
        The authenticated user.

    Raises:
        ApiError: With status 401 when the header is missing or the
            initData is invalid, or with status 403 when the user has
            not started the bot yet.
    """
    scheme, _, raw = request.headers.get("authorization", "").partition(" ")
    if scheme != "tma" or not raw:
        msg = "Falta la cabecera Authorization con initData."
        raise ApiError(401, "unauthorized", msg)

    bot_data = bot_data_of(request)
    cfg = bot_data["config"]
    try:
        user = validate_init_data(
            raw,
            cfg.telegram.token,
            cfg.webapp.init_data_max_age,
            int(time.time()),
        )
    except InitDataError as err:
        msg = "initData no valido."
        raise ApiError(401, "invalid_init_data", msg) from err

    if not await bot_data["db"].user_exists(user.id):
        msg = "Abre el chat y pulsa /start."
        raise ApiError(403, "not_started", msg)
    return user


def is_admin(request: Request, user: WebUser) -> bool:
    """Check whether the user is listed among the bot administrators.

    Args:
        request: Incoming HTTP request, used to read the configuration.
        user: Authenticated user to check.

    Returns:
        True if the user identifier is in the configured admin list.
    """
    cfg = bot_data_of(request)["config"]
    return user.id in cfg.telegram.admin_ids
