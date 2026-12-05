"""Shared Telegram context types for handlers and bot setup."""

from typing import Literal, TypedDict, cast, override

from pydantic import BaseModel, Field
from telegram.ext import Application, CallbackContext, ExtBot, JobQueue

from crtm_bot.apis.bicimad.client import BiciMadClient
from crtm_bot.apis.mbc.client import MbcClient
from crtm_bot.apis.metro.client import MetroClient
from crtm_bot.db import repository
from crtm_bot.domain.cache import AppCache
from crtm_bot.domain.transport import Transport
from crtm_bot.settings import AppConfig


class PendingAction(BaseModel, frozen=True):
    """Action waiting for the user's next message.

    Attributes:
        kind: Kind of action awaiting the user's input.
        transport: Transport network of the related stop, if any.
        station_id: Identifier of the related station, if any.
    """

    kind: Literal["suggest", "report", "rename"] = Field(
        description="Kind of action awaiting the user's next message.",
    )
    transport: Transport | None = Field(
        default=None,
        description="Transport network of the related stop, if any.",
    )
    station_id: str | None = Field(
        default=None,
        description="Identifier of the related station, if any.",
    )


class UserData(TypedDict, total=False):
    """Type of Application.user_data dictionary.

    Attributes:
        pending: Action waiting for the user's next message.
    """

    pending: PendingAction


class BotData(TypedDict):
    """Type of Application.bot_data dictionary.

    Attributes:
        config: Application configuration.
        cache: In-memory cache of transport data.
        db: Database access object.
        metro: Metro API client.
        bicimad: BiciMad API client.
        mbc: MBC bus API client.
    """

    config: AppConfig
    cache: AppCache
    db: repository.CRTMDatabase
    metro: MetroClient
    bicimad: BiciMadClient
    mbc: MbcClient


class CustomContext(
    CallbackContext[ExtBot[None], UserData, dict[str, object], BotData]
):
    """Custom class for context."""

    @property
    @override
    def application(self) -> "CustomApplication":
        """Return the application instance.

        Returns:
            The bot application, typed with the custom context and data.
        """
        return cast("CustomApplication", super().application)  # pyright: ignore[reportUnknownMemberType]


type CustomApplication = Application[
    ExtBot[None],
    CustomContext,
    UserData,
    dict[str, object],
    BotData,
    JobQueue[CustomContext],
]
"""Telegram application typed with the custom context and data."""
