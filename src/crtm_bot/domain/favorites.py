"""Favorite stop model.

Pure domain model. No I/O.
"""

from pydantic import BaseModel, Field


class FavoriteStop(BaseModel, frozen=True, from_attributes=True):
    """Favorite stop of a user, as stored in the database.

    Attributes:
        transport_id: Transport type identifier of the stop.
        stop_id: Stop identifier within the transport.
        alias: User-defined name for the stop.
    """

    transport_id: str = Field(
        description="Transport type identifier of the stop."
    )
    stop_id: str = Field(description="Stop identifier within the transport.")
    alias: str = Field(description="User-defined name for the stop.")
