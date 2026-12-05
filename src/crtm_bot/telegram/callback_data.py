"""Encode and decode typed Telegram inline keyboard callbacks."""

from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, Field

from crtm_bot.domain.transport import Transport

_SEPARATOR: Final[str] = "_"
"""Delimiter between the action and its arguments in a callback."""
_MAX_BYTES: Final[int] = 64
"""Maximum size in UTF-8 bytes allowed for a callback string."""
ALL_LINES: Final[str] = "A-Z"
"""Initial value that selects stations of every line starting letter."""


class Action(StrEnum):
    """Callback actions and the argument contract of each one.

    Attributes:
        MAIN: Main menu action.
        WEATHER: Weather view action.
        FAVORITES: Favorites list action.
        RENAME_MENU: Rename favorites menu action.
        TRAIN: Train line menu action.
        LINE: Line stations action.
        STATIONS: Stations filtered by initial action.
        TIME: Arrival times of a stop action.
        TIME_TRAIN: Arrival times with train context action.
        BUS: Bus menu action.
        FAV: Add favorite action.
        UNFAV: Remove favorite action.
        TIME_FAV: Arrival times of a favorite action.
        RENAME_FAV: Rename favorite action.

    Argument contracts (positional, in order):
        MAIN: No arguments.
        WEATHER: No arguments.
        FAVORITES: No arguments.
        RENAME_MENU: No arguments.
        TRAIN: transport.
        LINE: transport, line.
        STATIONS: transport, line, initial (or ALL_LINES).
        TIME: transport, station_id.
        TIME_TRAIN: transport, line, initial, station_id.
        BUS: transport.
        FAV: transport, station_id.
        UNFAV: transport, station_id.
        TIME_FAV: transport, station_id.
        RENAME_FAV: transport, station_id.
    """

    MAIN = "main"
    WEATHER = "weather"
    FAVORITES = "favs"
    RENAME_MENU = "renmenu"
    TRAIN = "train"
    LINE = "line"
    STATIONS = "stations"
    TIME = "time"
    TIME_TRAIN = "timetrain"
    BUS = "bus"
    FAV = "fav"
    UNFAV = "unfav"
    TIME_FAV = "timefav"
    RENAME_FAV = "renfav"


class CallbackData(BaseModel, frozen=True):
    """Structured payload carried by an inline keyboard button.

    Attributes:
        action: Action that the callback triggers.
        args: Positional arguments of the action, without separators.
    """

    action: Action = Field(description="Action that the callback triggers.")
    args: tuple[str, ...] = Field(
        default=(),
        description="Positional arguments of the action.",
    )

    def encode(self) -> str:
        """Serialize the callback into its Telegram string form.

        Joins the action value and its arguments with underscores.

        Returns:
            The encoded callback string.

        Raises:
            ValueError: If an argument contains an underscore or the
                encoded string exceeds 64 bytes in UTF-8.
        """
        for arg in self.args:
            if _SEPARATOR in arg:
                msg = f"Callback argument contains '_': {arg!r}"
                raise ValueError(msg)
        raw = _SEPARATOR.join((self.action.value, *self.args))
        if len(raw.encode("utf-8")) > _MAX_BYTES:
            msg = f"Callback data exceeds {_MAX_BYTES} bytes: {raw!r}"
            raise ValueError(msg)
        return raw

    @classmethod
    def parse(cls, raw: str) -> Self:
        """Deserialize a Telegram callback string.

        Splits the string on underscores and maps the first part to an
        Action.

        Args:
            raw: Encoded callback string received from Telegram.

        Returns:
            The decoded callback data.

        Raises:
            ValueError: If the action does not exist.
        """
        action_raw, *args = raw.split(_SEPARATOR)
        try:
            action = Action(action_raw)
        except ValueError as err:
            msg = f"Unknown callback action: {action_raw!r}"
            raise ValueError(msg) from err
        return cls(action=action, args=tuple(args))


def main() -> CallbackData:
    """Build the callback for the main menu.

    Returns:
        Callback data for the main menu.
    """
    return CallbackData(action=Action.MAIN)


def weather() -> CallbackData:
    """Build the callback for the weather view.

    Returns:
        Callback data for the weather view.
    """
    return CallbackData(action=Action.WEATHER)


def favorites() -> CallbackData:
    """Build the callback for the favorites list.

    Returns:
        Callback data for the favorites list.
    """
    return CallbackData(action=Action.FAVORITES)


def rename_menu() -> CallbackData:
    """Build the callback for the rename favorites menu.

    Returns:
        Callback data for the rename menu.
    """
    return CallbackData(action=Action.RENAME_MENU)


def train(transport: Transport) -> CallbackData:
    """Build the callback for the train line menu.

    Args:
        transport: Transport network to browse.

    Returns:
        Callback data for the train menu of the transport.
    """
    return CallbackData(action=Action.TRAIN, args=(transport,))


def line(transport: Transport, line: str) -> CallbackData:
    """Build the callback for the stations of a line.

    Args:
        transport: Transport network of the line.
        line: Line identifier.

    Returns:
        Callback data for the line view.
    """
    return CallbackData(action=Action.LINE, args=(transport, line))


def stations(
    transport: Transport,
    line: str,
    initial: str,
) -> CallbackData:
    """Build the callback for the stations of a line by initial.

    Args:
        transport: Transport network of the line.
        line: Line identifier.
        initial: Initial letter of the station name, or ALL_LINES.

    Returns:
        Callback data for the stations view.
    """
    return CallbackData(
        action=Action.STATIONS,
        args=(transport, line, initial),
    )


def time(transport: Transport, station_id: str) -> CallbackData:
    """Build the callback for the arrival times of a stop.

    Args:
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for the arrival times view.
    """
    return CallbackData(action=Action.TIME, args=(transport, station_id))


def time_train(
    transport: Transport,
    line: str,
    initial: str,
    station_id: str,
) -> CallbackData:
    """Build the callback for arrival times returning to a train menu.

    Args:
        transport: Transport network of the stop.
        line: Line identifier.
        initial: Initial letter of the station name, or ALL_LINES.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for the arrival times view with train context.
    """
    return CallbackData(
        action=Action.TIME_TRAIN,
        args=(transport, line, initial, station_id),
    )


def bus(transport: Transport) -> CallbackData:
    """Build the callback for the bus menu.

    Args:
        transport: Transport network of the bus menu.

    Returns:
        Callback data for the bus menu.
    """
    return CallbackData(action=Action.BUS, args=(transport,))


def fav(transport: Transport, station_id: str) -> CallbackData:
    """Build the callback that adds a stop to favorites.

    Args:
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for adding a favorite.
    """
    return CallbackData(action=Action.FAV, args=(transport, station_id))


def unfav(transport: Transport, station_id: str) -> CallbackData:
    """Build the callback that removes a stop from favorites.

    Args:
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for removing a favorite.
    """
    return CallbackData(action=Action.UNFAV, args=(transport, station_id))


def time_fav(transport: Transport, station_id: str) -> CallbackData:
    """Build the callback for the arrival times of a favorite.

    Args:
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for the favorite arrival times view.
    """
    return CallbackData(action=Action.TIME_FAV, args=(transport, station_id))


def rename_fav(transport: Transport, station_id: str) -> CallbackData:
    """Build the callback that renames a favorite stop.

    Args:
        transport: Transport network of the stop.
        station_id: Identifier of the stop or station.

    Returns:
        Callback data for renaming a favorite.
    """
    return CallbackData(action=Action.RENAME_FAV, args=(transport, station_id))
