"""Cache transport plan files on disk and detect their media type.

Plans are downloaded lazily, stored under a hash of their URL and served
from disk while fresh. A stale copy is served when the download fails.
"""

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import anyio

from crtm_bot.catalog.plans import PlanDownloadError, fetch_plan
from crtm_bot.catalog.storage import file_age, is_fresh, write_atomic
from crtm_bot.settings import PlanEntry

logger = logging.getLogger(__name__)

_HEAD_BYTES = 16
_RIFF_HEADER_BYTES = 12
_KEY_LENGTH = 16
_OCTET_STREAM = "application/octet-stream"
_LOCKS: dict[str, asyncio.Lock] = {}


@dataclass(slots=True, frozen=True)
class CachedPlan:
    """A plan file available on disk.

    Attributes:
        path: Local file that holds the plan content.
        media_type: Media type detected from the file content.
    """

    path: Path
    media_type: str


def detect_media_type(head: bytes) -> str:
    """Detect the media type of a file from its leading bytes.

    Args:
        head: First bytes of the file content.

    Returns:
        The detected media type, or 'application/octet-stream' when the
        signature is not recognized.
    """
    if head.startswith(b"%PDF"):
        return "application/pdf"
    if head.startswith(b"\x89PNG"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if (
        len(head) >= _RIFF_HEADER_BYTES
        and head[:4] == b"RIFF"
        and head[8:12] == b"WEBP"
    ):
        return "image/webp"
    return _OCTET_STREAM


async def _describe(path: Path) -> CachedPlan:
    """Build a cached plan description by reading the file head.

    Args:
        path: Local file that holds the plan content.

    Returns:
        The cached plan with its detected media type.

    Raises:
        OSError: If the file cannot be read.
    """
    async with await anyio.open_file(path, mode="rb") as f:
        head = await f.read(_HEAD_BYTES)
    return CachedPlan(path=path, media_type=detect_media_type(head))


async def cached_plan_path(
    entry: PlanEntry,
    cache_dir: Path,
    ttl_days: int,
    timeout_seconds: float,
) -> CachedPlan:
    """Return a local copy of a plan, downloading it when needed.

    A fresh cached copy is served without network access. Otherwise the
    plan is downloaded and stored atomically, with one download per URL
    at a time. If the download fails and a stale copy exists, the stale
    copy is served.

    Args:
        entry: Plan configuration with the URL to download.
        cache_dir: Folder where cached plan files are stored.
        ttl_days: Number of days a cached plan stays fresh.
        timeout_seconds: Maximum number of seconds for the download.

    Returns:
        The local plan file and its detected media type.

    Raises:
        PlanDownloadError: If the download fails and no cached copy
            exists.
    """
    key = hashlib.sha256(str(entry.url).encode()).hexdigest()[:_KEY_LENGTH]
    path = cache_dir / key
    ttl = timedelta(days=ttl_days)

    if is_fresh(await file_age(path), ttl):
        return await _describe(path)

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        if is_fresh(await file_age(path), ttl):
            return await _describe(path)
        try:
            plan = await fetch_plan(entry, timeout_seconds)
        except PlanDownloadError:
            if await file_age(path) is None:
                raise
            logger.warning("Serving stale cached plan '%s'", entry.name)
            return await _describe(path)
        await write_atomic(path, plan.content)

    return await _describe(path)
