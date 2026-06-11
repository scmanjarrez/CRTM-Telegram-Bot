"""Schemas for transport data and in-memory caches."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field
from pydantic.alias_generators import to_camel


class CamelCaseModel(
    BaseModel, alias_generator=to_camel, populate_by_name=True, frozen=True
):
    """Base model that uses camelCase for JSON serialization."""


class BiciMadStation(BaseModel, frozen=True):
    """Represents a BiciMad station."""

    id: str
    name: str


class CercaniasStation(CamelCaseModel, frozen=True):
    """Represents a Cercanias station."""

    id: int
    name: str
    line_ids: Sequence[str] = Field(default_factory=list)


class MetroStation(CamelCaseModel, frozen=True):
    """Represents a Metro station."""

    id: int
    name: str
    id_web: str = Field(alias="idweb")
    linea: str
    lat: float
    lon: float
    id_ocupacion: int | None = None
    zona: str | None = None
    id_matriz: int | None = None
    tipo_red: str | None = None
    id_ocupacion_desc: int | None = Field(
        default=None, alias="idOcupacionDESC"
    )
    id_ocupacion_asc: int | None = Field(default=None, alias="idOcupacionASC")
    aeropuerto: bool | None = None


class BusStation(CamelCaseModel, frozen=True):
    """Represents a bus station."""

    id: str
    name: str
    line_ids: Sequence[str] = Field(default_factory=list)


BUS_TYPES = Literal["emt", "interurbanos"]
"""Type of bus transport.

'emt' for EMT buses, 'interurbanos' for interurban buses."""


@dataclass(frozen=True)
class BiciMadCache:
    """In-memory cache of BiciMad stations."""

    station_id_map: Mapping[int, BiciMadStation]
    name_map: Mapping[str, BiciMadStation]


@dataclass(frozen=True)
class BusCache:
    """In-memory cache of bus stations."""

    station_id_map: Mapping[str, BusStation]
    name_map: Mapping[str, BusStation]


MetroInitialMap = Mapping[str, list[MetroStation]]
"""Mapping from initial letter to list of stations with that initial."""
MetroLineMap = Mapping[str, MetroInitialMap]
"""Mapping from line to initial map of stations in that line."""


@dataclass(frozen=True)
class MetroCache:
    """In-memory cache of Metro stations."""

    station_id_map: Mapping[int, MetroStation]
    name_map: Mapping[str, MetroStation]
    initial_map: MetroInitialMap
    line_map: MetroLineMap


CercaniasInitialMap = Mapping[str, list[CercaniasStation]]
CercaniasLineMap = Mapping[str, CercaniasInitialMap]


@dataclass(frozen=True)
class CercaniasCache:
    """In-memory cache of Cercanias stations."""

    station_id_map: Mapping[int, CercaniasStation]
    name_map: Mapping[str, CercaniasStation]
    initial_map: CercaniasInitialMap
    line_map: CercaniasLineMap


@dataclass(frozen=True)
class AppCache:
    """In-memory cache of transport data."""

    bicimad: BiciMadCache
    metro: MetroCache
    cercanias: CercaniasCache
    emt: BusCache
    interurbanos: BusCache
