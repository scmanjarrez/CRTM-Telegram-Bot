"""Async SQLite repository for users, transports and favorite stops."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from sqlalchemy import event, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import ConnectionPoolEntry

from crtm_bot.db.models import Base, Favorite, Transport, User
from crtm_bot.domain.favorites import FavoriteStop


def _enable_foreign_keys(
    dbapi_connection: DBAPIConnection,
    _record: ConnectionPoolEntry,
) -> None:
    """Turn on SQLite foreign key enforcement for a new connection.

    Args:
        dbapi_connection: Raw DBAPI connection being opened.
        _record: Connection pool record (unused).
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class CRTMDatabase:
    """Facade over the async SQLAlchemy engine used by the bot.

    Attributes:
        engine: Async engine bound to the SQLite database file.
    """

    def __init__(self, db_path: Path) -> None:
        """Create the engine and session factory for a database file.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.engine: AsyncEngine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}"
        )
        self._session_factory: async_sessionmaker[AsyncSession] = (
            async_sessionmaker(self.engine, expire_on_commit=False)
        )
        event.listen(self.engine.sync_engine, "connect", _enable_foreign_keys)

    @asynccontextmanager
    async def _session(self) -> AsyncGenerator[AsyncSession]:
        """Yield a session that commits on success and rolls back on error.

        Yields:
            An open async session bound to the engine.

        Raises:
            Exception: Any error raised inside the context, after rollback.
        """
        session = self._session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    async def setup(self) -> None:
        """Create all tables defined in the metadata if missing."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        """Dispose the engine and release pooled connections."""
        await self.engine.dispose()

    async def user_exists(self, user_id: int) -> bool:
        """Check whether a user is registered.

        Args:
            user_id: Telegram user identifier.

        Returns:
            True if the user exists, False otherwise.
        """
        async with self._session() as session:
            user = await session.get(User, user_id)
            return user is not None

    async def add_user(self, user_id: int) -> None:
        """Register a user, doing nothing if it already exists.

        Args:
            user_id: Telegram user identifier.
        """
        async with self._session() as session:
            stmt = (
                sqlite_insert(User)
                .values(user_id=user_id)
                .on_conflict_do_nothing()
            )
            _ = await session.execute(stmt)

    async def del_user(self, user_id: int) -> None:
        """Delete a user and, through cascade, all of its favorites.

        Args:
            user_id: Telegram user identifier.
        """
        async with self._session() as session:
            user = await session.get(User, user_id)
            if user is not None:
                await session.delete(user)

    async def get_favorites(self, user_id: int) -> list[FavoriteStop]:
        """Return the favorite stops of a user.

        Args:
            user_id: Telegram user identifier.

        Returns:
            Favorite stops of the user, as validated schema objects.
        """
        async with self._session() as session:
            stmt = select(Favorite).where(Favorite.user_id == user_id)
            result = await session.execute(stmt)
            return [
                FavoriteStop.model_validate(fav)
                for fav in result.scalars().all()
            ]

    async def favorite_exists(
        self, user_id: int, transport_id: str, stop_id: str
    ) -> bool:
        """Check whether a stop is already a favorite of a user.

        Args:
            user_id: Telegram user identifier.
            transport_id: Transport type identifier.
            stop_id: Stop identifier within the transport.

        Returns:
            True if the favorite exists, False otherwise.
        """
        async with self._session() as session:
            fav = await session.get(Favorite, (user_id, transport_id, stop_id))
            return fav is not None

    async def add_favorite(
        self, user_id: int, transport_id: str, stop_id: str, alias: str
    ) -> None:
        """Add a favorite stop, creating the transport if needed.

        If the favorite already exists, its alias is updated.

        Args:
            user_id: Telegram user identifier.
            transport_id: Transport type identifier.
            stop_id: Stop identifier within the transport.
            alias: User-defined name for the stop.
        """
        async with self._session() as session:
            stmt_transport = (
                sqlite_insert(Transport)
                .values(transport_id=transport_id)
                .on_conflict_do_nothing()
            )
            _ = await session.execute(stmt_transport)

            stmt_fav = (
                sqlite_insert(Favorite)
                .values(
                    user_id=user_id,
                    transport_id=transport_id,
                    stop_id=stop_id,
                    alias=alias,
                )
                .on_conflict_do_update(
                    index_elements=["user_id", "transport_id", "stop_id"],
                    set_={"alias": alias},
                )
            )
            _ = await session.execute(stmt_fav)

    async def rename_favorite(
        self, user_id: int, transport_id: str, stop_id: str, alias: str
    ) -> None:
        """Change the alias of an existing favorite stop.

        Args:
            user_id: Telegram user identifier.
            transport_id: Transport type identifier.
            stop_id: Stop identifier within the transport.
            alias: New user-defined name for the stop.
        """
        async with self._session() as session:
            fav = await session.get(Favorite, (user_id, transport_id, stop_id))
            if fav is not None:
                fav.alias = alias

    async def del_favorite(
        self, user_id: int, transport_id: str, stop_id: str
    ) -> None:
        """Remove a favorite stop.

        Args:
            user_id: Telegram user identifier.
            transport_id: Transport type identifier.
            stop_id: Stop identifier within the transport.
        """
        async with self._session() as session:
            fav = await session.get(Favorite, (user_id, transport_id, stop_id))
            if fav is not None:
                await session.delete(fav)
