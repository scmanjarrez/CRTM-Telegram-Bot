"""Shared file utilities for the catalog.

Provides atomic writes for catalog data files and helpers to evaluate
the age of cached files against a time-to-live.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import anyio


async def write_atomic(path: Path, data: bytes) -> None:
    """Write bytes to a file atomically.

    Creates the parent folder of the target file when it does not exist.
    The data is written to a temporary sibling file that then replaces the
    target, so an interrupted write never corrupts the previous file.

    Args:
        path: Destination file to write.
        data: Raw bytes to store in the destination file.

    Raises:
        OSError: If the file cannot be written or replaced.
    """
    tmp_path = path.with_name(f"{path.name}.tmp")

    await anyio.Path(path.parent).mkdir(parents=True, exist_ok=True)
    async with await anyio.open_file(tmp_path, mode="wb") as f:
        _ = await f.write(data)
    _ = await anyio.Path(tmp_path).replace(path)


async def file_age(path: Path) -> timedelta | None:
    """Return how long ago a file was last modified.

    The age is computed from the file modification time against the
    current UTC time.

    Args:
        path: File whose modification time is evaluated.

    Returns:
        The elapsed time since the last modification, or None when the
        file does not exist.
    """
    try:
        stat = await anyio.Path(path).stat()
    except FileNotFoundError:
        return None
    modified = datetime.fromtimestamp(stat.st_mtime, tz=UTC)
    return datetime.now(UTC) - modified


def is_fresh(age: timedelta | None, ttl: timedelta) -> bool:
    """Check whether a cached file is still within its time-to-live.

    Args:
        age: Elapsed time since the file was modified, or None when the
            file does not exist.
        ttl: Maximum age a file may have to be considered fresh.

    Returns:
        True when the file exists and its age is below the time-to-live,
        False otherwise.
    """
    return age is not None and age < ttl
