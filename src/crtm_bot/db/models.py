"""SQLAlchemy ORM models for users, transports and favorite stops."""

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Common declarative base for all database models."""


class User(Base):
    """Bot user identified by its Telegram user id.

    Attributes:
        user_id: Telegram user identifier (primary key).
        favorites: Favorite stops owned by the user.
    """

    __tablename__: str = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True)

    favorites: Mapped[list["Favorite"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Transport(Base):
    """Transport type that can be referenced by favorites.

    Attributes:
        transport_id: Transport type identifier (primary key).
        favorites: Favorites that reference this transport.
    """

    __tablename__: str = "transports"

    transport_id: Mapped[str] = mapped_column(String, primary_key=True)

    favorites: Mapped[list["Favorite"]] = relationship(
        back_populates="transport",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Favorite(Base):
    """Favorite stop of a user for a given transport.

    Attributes:
        user_id: Owner user identifier (part of the primary key).
        transport_id: Transport type identifier (part of the primary key).
        stop_id: Stop identifier within the transport (part of the key).
        alias: User-defined name for the stop.
        user: Owner user relationship.
        transport: Transport relationship.
    """

    __tablename__: str = "favorites"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True
    )
    transport_id: Mapped[str] = mapped_column(
        ForeignKey("transports.transport_id", ondelete="CASCADE"),
        primary_key=True,
    )
    stop_id: Mapped[str] = mapped_column(String, primary_key=True)
    alias: Mapped[str] = mapped_column(String)

    user: Mapped[User] = relationship(back_populates="favorites")
    transport: Mapped[Transport] = relationship(back_populates="favorites")
