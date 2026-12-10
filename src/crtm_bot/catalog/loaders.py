"""Load transport raw data files into in-memory station caches."""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

import anyio
import ijson

from crtm_bot.apis.bicimad.schemas import BiciMadStationElement
from crtm_bot.apis.mbc.network_schemas import (
    BusLineElement,
    CercaniasStationElement,
)
from crtm_bot.catalog.download import download_api_data
from crtm_bot.domain.cache import (
    AppCache,
    BiciMadCache,
    BusCache,
    CercaniasCache,
    CercaniasInitialMap,
    CercaniasLineMap,
    MetroCache,
    MetroInitialMap,
    MetroLineMap,
)
from crtm_bot.domain.routes import BusRoute, BusVariant
from crtm_bot.domain.stations import (
    BiciMadStation,
    BusStation,
    CercaniasStation,
    MetroStation,
)

if TYPE_CHECKING:
    from pathlib import Path

    from crtm_bot.catalog.download import CacheApplication
    from crtm_bot.settings import PathsConfig


async def _ensure_raw_data_files(paths_cfg: PathsConfig) -> None:
    """Check that every raw data file needed by the cache exists.

    Args:
        paths_cfg: Data file locations read from the configuration.

    Raises:
        FileNotFoundError: If a required raw data file is missing.
    """
    required = (
        paths_cfg.bicimad_json,
        paths_cfg.metro_json,
        paths_cfg.cercanias_json,
        paths_cfg.emt_json,
        paths_cfg.interurbanos_json,
    )
    for path in required:
        if not await anyio.Path(path).exists():
            msg = (
                f"Missing raw data file '{path}'. Check the API connection "
                "and credentials, then restart the bot to download it again."
            )
            raise FileNotFoundError(msg)


async def _load_bicimad_raw_data(path: Path) -> BiciMadCache:
    """Load BiciMad stations from the raw data file into memory.

    Args:
        path: BiciMad raw data file to read.

    Returns:
        Cache indexed by station number and by station name.
    """
    station_id_map: dict[str, BiciMadStation] = {}
    name_map: dict[str, BiciMadStation] = {}

    async with await anyio.open_file(path, mode="rb") as f:
        async for raw_data in ijson.items_async(f, "item"):
            data = BiciMadStationElement.model_validate(raw_data)
            station = BiciMadStation(
                number=data.number,
                api_id=data.id,
                name=data.name,
                lat=data.geometry.coordinates[1],
                lon=data.geometry.coordinates[0],
            )
            station_id_map[station.number] = station
            name_map[station.name] = station

    return BiciMadCache(
        station_id_map=station_id_map,
        name_map=name_map,
    )


async def _load_metro_raw_data(path: Path) -> MetroCache:
    """Load Metro stations from the raw data file into memory.

    Args:
        path: Metro raw data file to read.

    Returns:
        Cache indexed by id, name, initial and line.
    """
    station_id_map: dict[int, MetroStation] = {}
    name_map: dict[str, MetroStation] = {}
    initial_map: MetroInitialMap = defaultdict(list)
    line_map: MetroLineMap = defaultdict(lambda: defaultdict(list))

    async with await anyio.open_file(path, mode="rb") as f:
        async for raw_data in ijson.items_async(
            f, "red.estaciones.estacion.item"
        ):
            station = MetroStation.model_validate(raw_data)
            station_id_map[station.id] = station
            name_map[station.name] = station
            initial = station.name[0]
            initial_map[initial].append(station)
            line_map[station.line][initial].append(station)

    return MetroCache(
        station_id_map=station_id_map,
        name_map=name_map,
        initial_map=dict(initial_map),
        line_map={line: dict(initial) for line, initial in line_map.items()},
    )


async def _load_cercanias_raw_data(path: Path) -> CercaniasCache:
    """Load Cercanias stations from the raw data file into memory.

    Args:
        path: Cercanias raw data file to read.

    Returns:
        Cache indexed by id, name, initial and line.
    """
    station_id_map: dict[int, CercaniasStation] = {}
    name_map: dict[str, CercaniasStation] = {}
    initial_map: CercaniasInitialMap = defaultdict(list)
    line_map: CercaniasLineMap = defaultdict(lambda: defaultdict(list))

    async with await anyio.open_file(path, mode="rb") as f:
        async for raw_data in ijson.items_async(f, "item"):
            data = CercaniasStationElement.model_validate(raw_data)
            station = CercaniasStation(
                id=data.station.code,
                name=data.station.name,
                lat=data.station.latitude,
                lon=data.station.longitude,
                line_ids=list({route.line_name for route in data.routes}),
            )
            station_id_map[station.id] = station
            name_map[station.name] = station
            initial = station.name[0]
            initial_map[initial].append(station)
            for line in station.line_ids:
                line_map[line][initial].append(station)

    return CercaniasCache(
        station_id_map=station_id_map,
        name_map=name_map,
        initial_map=dict(initial_map),
        line_map={line: dict(initial) for line, initial in line_map.items()},
    )


def _stop_code_map(line: BusLineElement) -> dict[str, int]:
    """Map the internal stop identifiers of a line to public stop codes.

    Args:
        line: Bus line element holding the stops of the line.

    Returns:
        Public stop code indexed by internal stop identifier.
    """
    return {stop.id: stop.code for stop in line.stops}


def _build_variants(line: BusLineElement) -> tuple[BusVariant, ...]:
    """Build the deduplicated variants of a bus line.

    Keeps, for each (direction, headsign) pair, the stop sequence with
    the most stops. Unknown stop identifiers are dropped and variants
    without stops are discarded.

    Args:
        line: Bus line element holding the direction sequences.

    Returns:
        Variants sorted by direction and headsign.
    """
    id_to_code = _stop_code_map(line)
    best: dict[tuple[int, str], tuple[int, ...]] = {}
    for sequence in line.route_data.direction_sequences:
        stop_codes = tuple(
            id_to_code[stop_id]
            for stop_id in sequence.stop_ids
            if stop_id in id_to_code
        )
        if not stop_codes:
            continue
        key = (sequence.direction, sequence.headsign)
        current = best.get(key)
        if current is None or len(stop_codes) > len(current):
            best[key] = stop_codes
    return tuple(
        BusVariant(direction=direction, headsign=headsign, stop_ids=stop_ids)
        for (direction, headsign), stop_ids in sorted(best.items())
    )


def _build_bus_route(line: BusLineElement) -> BusRoute:
    """Build the route model of a bus line.

    Args:
        line: Bus line element to convert.

    Returns:
        Route with its public code, name and variants.
    """
    header = line.route_data
    return BusRoute(
        route_id=header.route_id,
        code=header.route_code,
        name=header.line_name,
        variants=_build_variants(line),
    )


async def _load_bus_raw_data(path: Path) -> BusCache:
    """Load bus stops, routes and stop-to-route links from a raw file.

    Args:
        path: Bus raw data file (EMT or interurban) to read.

    Returns:
        Cache indexed by stop code, stop name, API route id and stop code
        with the public line codes serving each stop.
    """
    station_id_map: dict[int, BusStation] = {}
    name_map: dict[str, BusStation] = {}
    route_codes: dict[str, str] = {}
    routes: dict[str, BusRoute] = {}
    stop_routes: defaultdict[int, set[str]] = defaultdict(set)
    async with await anyio.open_file(path, mode="rb") as f:
        async for raw_data in ijson.items_async(f, "item"):
            line = BusLineElement.model_validate(raw_data)
            route = _build_bus_route(line)
            routes[route.route_id] = route
            route_codes[route.route_id] = route.code
            for data in line.stops:
                station = BusStation(
                    id=data.code,
                    name=data.name,
                    lat=data.latitude,
                    lon=data.longitude,
                )
                station_id_map[station.id] = station
                name_map[station.name] = station
            for variant in route.variants:
                for stop_code in variant.stop_ids:
                    stop_routes[stop_code].add(route.code)

    return BusCache(
        station_id_map=station_id_map,
        name_map=name_map,
        route_codes=route_codes,
        routes=routes,
        stop_routes={
            stop_code: tuple(sorted(codes))
            for stop_code, codes in stop_routes.items()
        },
    )


async def load_cache(
    application: CacheApplication, *, force: bool = False
) -> AppCache:
    """Update transport data and cache.

    Falls back to the existing raw data files when a download fails.

    Args:
        application: Telegram application holding the API managers.
        force: Download the data even when the raw files are still fresh.

    Returns:
        In-memory cache of all transport data.

    Raises:
        FileNotFoundError: If a required raw data file is still missing
            after the download attempt.
    """
    cfg = application.bot_data["config"]
    await download_api_data(application, force=force)
    await _ensure_raw_data_files(cfg.paths)
    bicimad_cache = await _load_bicimad_raw_data(cfg.paths.bicimad_json)
    metro_cache = await _load_metro_raw_data(cfg.paths.metro_json)
    cercanias_cache = await _load_cercanias_raw_data(cfg.paths.cercanias_json)
    emt_cache = await _load_bus_raw_data(cfg.paths.emt_json)
    interurbanos_cache = await _load_bus_raw_data(cfg.paths.interurbanos_json)

    return AppCache(
        bicimad=bicimad_cache,
        metro=metro_cache,
        cercanias=cercanias_cache,
        emt=emt_cache,
        interurbanos=interurbanos_cache,
    )
