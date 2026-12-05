"""Download transport APIs data and save it into raw data files.

Fetches the MBC and BiciMAD catalogs through their clients and writes
each group as a JSON raw data file.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Final, Protocol, TypedDict

import anyio
import httpx2
from pydantic import ValidationError

from crtm_bot.apis.bicimad.schemas import BiciMadStationElement
from crtm_bot.apis.errors import ApiResponseError, ApiTokenRenewError
from crtm_bot.apis.mbc.network_schemas import (
    BusLineElement,
    CercaniasStationElement,
)

if TYPE_CHECKING:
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


async def download_api_data(application: CacheApplication) -> None:
    """Download the latest data from the APIs and save it to raw data files.

    MBC and BiciMAD are downloaded as independent groups. If a group fails,
    the error is logged and its existing raw data files are kept.

    Args:
        application: Telegram application holding the API clients.
    """
    cfg = application.bot_data["config"]
    await _download_mbc_data(application.bot_data["mbc"], cfg.paths)
    await _download_bicimad_data(
        application.bot_data["bicimad"], cfg.paths.bicimad_json
    )


async def _download_mbc_data(
    mbc_client: MbcClient, paths_cfg: PathsConfig
) -> None:
    """Download EMT, interurban and Cercanias data and save it.

    Args:
        mbc_client: MBC API client used to fetch the data.
        paths_cfg: Data file locations where each group is saved.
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


async def _download_bicimad_data(
    bicimad_client: BiciMadClient, filename: Path
) -> None:
    """Download BiciMAD stations data and save it.

    Args:
        bicimad_client: BiciMAD API client used to fetch the data.
        filename: Destination raw data file for the BiciMAD stations.
    """
    try:
        stations = await bicimad_client.fetch_all_stations()
        await _save_api_data(stations, filename)
    except _DOWNLOAD_ERRORS:
        logger.exception(
            "BiciMAD data download failed, keeping existing files"
        )


async def _save_api_data[
    T: (BusLineElement, CercaniasStationElement, BiciMadStationElement)
](elements: list[T], filename: Path) -> None:
    """Serialize API elements to a JSON raw data file.

    Creates the parent folder of the target file when it does not exist.
    The data is written to a temporary sibling file that then replaces the
    target, so an interrupted write never corrupts the previous file.

    Args:
        elements: API elements to serialize.
        filename: Destination file chosen by the caller.

    Raises:
        OSError: If the file cannot be written or replaced.
    """
    data = [e.model_dump(mode="json", by_alias=True) for e in elements]
    tmp_filename = filename.with_name(f"{filename.name}.tmp")

    await anyio.Path(filename.parent).mkdir(parents=True, exist_ok=True)
    async with await anyio.open_file(tmp_filename, mode="wb") as f:
        _ = await f.write(json.dumps(data).encode())
        _ = await f.write(b"\n")
    _ = await anyio.Path(tmp_filename).replace(filename)
