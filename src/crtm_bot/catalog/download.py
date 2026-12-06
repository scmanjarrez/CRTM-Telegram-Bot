"""Download transport APIs data and save it into raw data files.

Fetches the MBC and BiciMAD catalogs through their clients and writes
each group as a JSON raw data file. A group whose files are still within
the configured time-to-live is skipped unless a download is forced.
"""

from __future__ import annotations

import json
import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Final, Protocol, TypedDict

import httpx2
from pydantic import ValidationError

from crtm_bot.apis.bicimad.schemas import BiciMadStationElement
from crtm_bot.apis.errors import ApiResponseError, ApiTokenRenewError
from crtm_bot.apis.mbc.network_schemas import (
    BusLineElement,
    CercaniasStationElement,
)
from crtm_bot.catalog.storage import file_age, is_fresh, write_atomic

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from crtm_bot.apis.bicimad.client import BiciMadClient
    from crtm_bot.apis.mbc.client import MbcClient
    from crtm_bot.settings import AppConfig, PathsConfig

logger = logging.getLogger(__name__)

_DOWNLOAD_ERRORS: Final[tuple[type[Exception], ...]] = (
    httpx2.HTTPError,
    ApiResponseError,
    ApiTokenRenewError,
    ValidationError,
    OSError,
)
"""Exceptions that are logged and skipped during API data downloads."""


class CacheBotData(TypedDict):
    """Subset of the bot data needed to download and load API data.

    Attributes:
        bicimad: BiciMAD API client.
        mbc: MBC API client.
        config: Application configuration holding the data file paths.
    """

    bicimad: BiciMadClient
    mbc: MbcClient
    config: AppConfig


class CacheApplication(Protocol):
    """Structural view of the Telegram application used by the catalog."""

    @property
    def bot_data(self) -> CacheBotData:
        """Return the shared bot data holding the API clients.

        Returns:
            Bot data with the BiciMAD and MBC API clients.
        """
        ...


async def download_api_data(
    application: CacheApplication, *, force: bool = False
) -> dict[str, bool]:
    """Download the latest API data for each group when it is stale.

    MBC and BiciMAD are handled as independent groups. A group is stale
    when any of its files is missing or older than the configured
    catalog time-to-live. Fresh groups are skipped unless 'force' is True.
    If a download fails, the error is logged and the existing raw data
    files of the group are kept.

    Args:
        application: Telegram application holding the API clients.
        force: Download every group even when its files are still fresh.

    Returns:
        Summary keyed by group name ('MBC' and 'BiciMAD'). The value is
        True when the group is up to date, either freshly downloaded or
        skipped as fresh, and False when its download failed.
    """
    cfg = application.bot_data["config"]
    ttl = timedelta(days=cfg.bot.catalog_ttl_days)
    mbc_files = [
        cfg.paths.emt_json,
        cfg.paths.interurbanos_json,
        cfg.paths.cercanias_json,
    ]
    bicimad_file = cfg.paths.bicimad_json

    mbc_ok = True
    if not await _is_group_fresh("MBC", mbc_files, ttl, force=force):
        mbc_ok = await _download_mbc_data(
            application.bot_data["mbc"], cfg.paths
        )

    bicimad_ok = True
    if not await _is_group_fresh("BiciMAD", [bicimad_file], ttl, force=force):
        bicimad_ok = await _download_bicimad_data(
            application.bot_data["bicimad"], bicimad_file
        )
    return {"MBC": mbc_ok, "BiciMAD": bicimad_ok}


async def _is_group_fresh(
    group: str,
    files: Sequence[Path],
    ttl: timedelta,
    *,
    force: bool,
) -> bool:
    """Check whether a group of raw data files can skip its download.

    The group age is the age of its oldest file. A missing file makes the
    group stale.

    Args:
        group: Group name used in the log message.
        files: Raw data files that belong to the group.
        ttl: Maximum age the group may have to be considered fresh.
        force: When True, the group is never considered fresh.

    Returns:
        True when the group is fresh and the download can be skipped,
        False otherwise.
    """
    if force:
        return False
    ages = [await file_age(path) for path in files]
    known = [age for age in ages if age is not None]
    if len(known) < len(files):
        return False
    oldest = max(known)
    if not is_fresh(oldest, ttl):
        return False
    logger.info(
        "%s catalog is fresh (age %s), skipping download", group, oldest
    )
    return True


async def _download_mbc_data(
    mbc_client: MbcClient, paths_cfg: PathsConfig
) -> bool:
    """Download EMT, interurban and Cercanias data and save it.

    Args:
        mbc_client: MBC API client used to fetch the data.
        paths_cfg: Data file locations where each group is saved.

    Returns:
        True when the download and save succeeded, False otherwise.
    """
    try:
        catalog = await mbc_client.fetch_network_catalog()
        await _save_api_data(catalog.emt_elements, paths_cfg.emt_json)
        await _save_api_data(
            catalog.interurbanos_elements,
            paths_cfg.interurbanos_json,
        )
        await _save_api_data(
            catalog.cercanias_elements, paths_cfg.cercanias_json
        )
    except _DOWNLOAD_ERRORS:
        logger.exception("MBC data download failed, keeping existing files")
        return False
    return True


async def _download_bicimad_data(
    bicimad_client: BiciMadClient, filename: Path
) -> bool:
    """Download BiciMAD stations data and save it.

    Args:
        bicimad_client: BiciMAD API client used to fetch the data.
        filename: Destination raw data file for the BiciMAD stations.

    Returns:
        True when the download and save succeeded, False otherwise.
    """
    try:
        stations = await bicimad_client.fetch_all_stations()
        await _save_api_data(stations, filename)
    except _DOWNLOAD_ERRORS:
        logger.exception(
            "BiciMAD data download failed, keeping existing files"
        )
        return False
    return True


async def _save_api_data[
    T: (BusLineElement, CercaniasStationElement, BiciMadStationElement)
](elements: list[T], filename: Path) -> None:
    """Serialize API elements to a JSON raw data file.

    The file is written atomically through the shared catalog storage, so
    an interrupted write never corrupts the previous file.

    Args:
        elements: API elements to serialize.
        filename: Destination file chosen by the caller.

    Raises:
        OSError: If the file cannot be written or replaced.
    """
    data = [e.model_dump(mode="json", by_alias=True) for e in elements]
    await write_atomic(filename, json.dumps(data).encode() + b"\n")
