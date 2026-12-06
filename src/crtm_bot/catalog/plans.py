"""Download transport plan files and index their cached Telegram ids.

Fetches public plan files over HTTP and keeps a persistent index that
maps each plan URL to the Telegram file_id cached for it.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import anyio
import httpx2
from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    TypeAdapter,
    ValidationError,
)

from crtm_bot.catalog.storage import write_atomic
from crtm_bot.settings import PlanEntry

logger = logging.getLogger(__name__)

_ALLOWED_TYPES: frozenset[str] = frozenset(
    {"application/pdf", "image/png", "image/jpeg", "image/webp"},
)
_MAX_BYTES = 20 * 1024 * 1024
_HTTP_OK = 200


class PlanDownloadError(Exception):
    """Raised when a transport plan cannot be downloaded.

    The download fails on network errors, non-200 statuses, unexpected
    content types or files larger than the allowed size.
    """


@dataclass(slots=True, frozen=True)
class PlanFile:
    """A downloaded transport plan file.

    Attributes:
        content: Raw bytes of the plan file.
        filename: Name of the file taken from the plan URL path.
    """

    content: bytes
    filename: str


def _filename_from_url(url: str) -> str:
    """Return the last non-empty segment of the URL path.

    Args:
        url: Absolute URL whose path ends with the file name.

    Returns:
        The last non-empty segment of the URL path.

    Raises:
        PlanDownloadError: If the URL path has no segment to use.
    """
    segments = [s for s in urlsplit(url).path.split("/") if s]
    if not segments:
        msg = f"URL without file name: {url}"
        raise PlanDownloadError(msg)
    return segments[-1]


async def fetch_plan(entry: PlanEntry, timeout_seconds: float) -> PlanFile:
    """Download a transport plan file from its configured URL.

    Sends the configured User-Agent when present and follows redirects.
    The content is only accepted when the response is HTTP 200, has an
    allowed content type and does not exceed the size limit.

    Args:
        entry: Plan configuration with the URL and optional User-Agent.
        timeout_seconds: Maximum number of seconds for the HTTP request.

    Returns:
        The downloaded plan content and its file name.

    Raises:
        PlanDownloadError: If the download fails or the response is not
            a valid plan file.
    """
    url = str(entry.url)
    headers: dict[str, str] = {}
    if entry.user_agent is not None:
        headers["User-Agent"] = entry.user_agent

    try:
        async with httpx2.AsyncClient(
            follow_redirects=True,
            timeout=timeout_seconds,
            headers=headers,
        ) as client:
            response = await client.get(url)
    except httpx2.HTTPError as err:
        msg = f"Cannot download plan '{entry.name}'"
        raise PlanDownloadError(msg) from err

    if response.status_code != _HTTP_OK:
        msg = f"Plan '{entry.name}' returned status {response.status_code}"
        raise PlanDownloadError(msg)

    content_type = (
        (response.headers.get("content-type", "").split(";", 1)[0])
        .strip()
        .lower()
    )
    if content_type not in _ALLOWED_TYPES:
        msg = f"Plan '{entry.name}' has unsupported type '{content_type}'"
        raise PlanDownloadError(msg)

    content = response.content
    if len(content) > _MAX_BYTES:
        msg = f"Plan '{entry.name}' exceeds {_MAX_BYTES} bytes"
        raise PlanDownloadError(msg)

    return PlanFile(content=content, filename=_filename_from_url(url))


class PlanCacheEntry(BaseModel, frozen=True):
    """Cached Telegram file_id of a downloaded plan.

    Attributes:
        file_id: Telegram file_id of the uploaded plan file.
        fetched_at: Moment the plan was last downloaded.
    """

    file_id: str = Field(
        description="Telegram file_id of the uploaded plan file.",
    )
    fetched_at: AwareDatetime = Field(
        description="Moment the plan was last downloaded.",
    )


PlanIndex = dict[str, PlanCacheEntry]

_INDEX_ADAPTER: TypeAdapter[PlanIndex] = TypeAdapter(PlanIndex)


async def load_plan_index(path: Path) -> PlanIndex:
    """Load the persistent plan index from disk.

    A missing or corrupted index file yields an empty index. Corruption
    is logged as a warning and does not raise.

    Args:
        path: JSON file that stores the plan index.

    Returns:
        The index keyed by plan URL, or an empty index.
    """
    index_path = anyio.Path(path)
    if not await index_path.exists():
        return {}
    try:
        raw = await index_path.read_bytes()
        return _INDEX_ADAPTER.validate_json(raw)
    except (OSError, ValidationError):
        logger.warning("Discarding corrupted plan index at %s", path)
        return {}


async def save_plan_index(path: Path, index: PlanIndex) -> None:
    """Persist the plan index to disk atomically.

    Args:
        path: JSON file that stores the plan index.
        index: Index keyed by plan URL to write.

    Raises:
        OSError: If the index file cannot be written.
    """
    await write_atomic(path, _INDEX_ADAPTER.dump_json(index))


def is_entry_fresh(
    entry: PlanCacheEntry,
    ttl_days: int,
    now: datetime | None = None,
) -> bool:
    """Check whether a cached plan is still within its time-to-live.

    Args:
        entry: Cached plan entry to evaluate.
        ttl_days: Number of days a cached plan stays valid.
        now: Aware reference moment. Defaults to the current UTC time.

    Returns:
        True if the entry was fetched less than ttl_days ago.
    """
    current = now if now is not None else datetime.now(UTC)
    return current - entry.fetched_at < timedelta(days=ttl_days)
