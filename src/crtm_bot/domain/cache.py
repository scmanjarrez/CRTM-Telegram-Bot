"""In-memory cache structures for transport station data.

Pure domain models. No I/O.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from crtm_bot.domain.routes import BusRoute
from crtm_bot.domain.stations import (
    BiciMadStation,
    BusStation,
    CercaniasStation,
    MetroStation,
)

MetroInitialMap = Mapping[str, list[MetroStation]]
"""Mapping from initial letter to list of stations with that initial."""
MetroLineMap = Mapping[str, MetroInitialMap]
"""Mapping from line to initial map of stations in that line."""

CercaniasInitialMap = Mapping[str, list[CercaniasStation]]
"""Mapping from initial letter to Cercanias stations with that initial."""
CercaniasLineMap = Mapping[str, CercaniasInitialMap]
"""Mapping from line to initial map of Cercanias stations in that line."""


@dataclass(frozen=True, slots=True)
class BiciMadCache:
    """In-memory cache of BiciMad stations.

    Attributes:
        station_id_map: BiciMad stations indexed by public number.
        name_map: BiciMad stations indexed by name.
    """

    station_id_map: Mapping[str, BiciMadStation]
    name_map: Mapping[str, BiciMadStation]


@dataclass(frozen=True, slots=True)
class BusCache:
    """In-memory cache of bus stations.

    Attributes:
        station_id_map: Bus stations indexed by numeric id.
        name_map: Bus stations indexed by name.
        route_codes: Displayed line code indexed by API route id.
        routes: Bus routes indexed by API route id.
        stop_routes: Sorted line codes serving each stop code.
    """

    station_id_map: Mapping[int, BusStation]
    name_map: Mapping[str, BusStation]
    route_codes: Mapping[str, str]
    routes: Mapping[str, BusRoute]
    stop_routes: Mapping[int, tuple[str, ...]]


@dataclass(frozen=True, slots=True)
class MetroCache:
    """In-memory cache of Metro stations.

    Attributes:
        station_id_map: Metro stations indexed by numeric id.
        name_map: Metro stations indexed by name.
        initial_map: Metro stations grouped by initial letter.
        line_map: Metro initial maps grouped by line.
    """

    station_id_map: Mapping[int, MetroStation]
    name_map: Mapping[str, MetroStation]
    initial_map: MetroInitialMap
    line_map: MetroLineMap


@dataclass(frozen=True, slots=True)
class CercaniasCache:
    """In-memory cache of Cercanias stations.

    Attributes:
        station_id_map: Cercanias stations indexed by numeric id.
        name_map: Cercanias stations indexed by name.
        initial_map: Cercanias stations grouped by initial letter.
        line_map: Cercanias initial maps grouped by line.
    """

    station_id_map: Mapping[int, CercaniasStation]
    name_map: Mapping[str, CercaniasStation]
    initial_map: CercaniasInitialMap
    line_map: CercaniasLineMap


@dataclass(frozen=True, slots=True)
class AppCache:
    """In-memory cache of transport data.

    Attributes:
        bicimad: BiciMad station cache.
        metro: Metro station cache.
        cercanias: Cercanias station cache.
        emt: EMT bus station cache.
        interurbanos: Interurban bus station cache.
    """

    bicimad: BiciMadCache
    metro: MetroCache
    cercanias: CercaniasCache
    emt: BusCache
    interurbanos: BusCache
