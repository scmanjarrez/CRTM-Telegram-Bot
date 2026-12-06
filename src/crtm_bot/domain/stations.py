"""Station models for BiciMAD, bus, Metro and Cercanias networks.

Pure domain models. No I/O.
"""

from collections.abc import Sequence

from pydantic import BaseModel, Field
from pydantic.alias_generators import to_camel


class CamelCaseModel(
    BaseModel, alias_generator=to_camel, populate_by_name=True, frozen=True
):
    """Base model that uses camelCase for JSON serialization."""


class BiciMadStation(BaseModel, frozen=True):
    """Represents a BiciMad station.

    Attributes:
        number: Public station number, used as cache key.
        api_id: Numeric station identifier required by the BiciMad API.
        name: Human-readable station name.
        lat: Latitude of the station.
        lon: Longitude of the station.
    """

    number: str = Field(description="Public station number, cache key.")
    api_id: int = Field(description="Numeric station id for the BiciMad API.")
    name: str = Field(description="Human-readable station name.")
    lat: float = Field(description="Latitude of the station.")
    lon: float = Field(description="Longitude of the station.")


class BusStation(CamelCaseModel, frozen=True):
    """Represents a bus station.

    Attributes:
        id: Numeric bus stop identifier.
        name: Human-readable stop name.
        lat: Latitude of the stop.
        lon: Longitude of the stop.
    """

    id: int = Field(description="Numeric bus stop identifier.")
    name: str = Field(description="Human-readable stop name.")
    lat: float = Field(description="Latitude of the stop.")
    lon: float = Field(description="Longitude of the stop.")


class MetroStation(CamelCaseModel, frozen=True):
    """Represents a Metro station.

    Attributes:
        id: Numeric Metro station identifier.
        name: Human-readable station name.
        id_web: Web identifier of the station, from the 'idweb' field.
        line: Metro line the station belongs to, from the 'linea' field.
        lat: Latitude of the station.
        lon: Longitude of the station.
        id_occupancy: Occupancy identifier, if available.
        zone: Fare zone of the station, if available.
        id_parent: Parent station identifier, if any.
        network_type: Network type of the station, if available.
        id_occupancy_desc: Descending occupancy identifier, if available.
        id_occupancy_asc: Ascending occupancy identifier, if available.
        airport: Whether the station serves an airport, if known.
    """

    id: int = Field(description="Numeric Metro station identifier.")
    name: str = Field(description="Human-readable station name.")
    id_web: str = Field(
        alias="idweb", description="Web identifier of the station."
    )
    line: str = Field(
        alias="linea", description="Metro line the station belongs to."
    )
    lat: float = Field(description="Latitude of the station.")
    lon: float = Field(description="Longitude of the station.")
    id_occupancy: int | None = Field(
        default=None,
        alias="idOcupacion",
        description="Occupancy identifier, if available.",
    )
    zone: str | None = Field(
        default=None,
        alias="zona",
        description="Fare zone of the station, if available.",
    )
    id_parent: int | None = Field(
        default=None,
        alias="idMatriz",
        description="Parent station identifier, if any.",
    )
    network_type: str | None = Field(
        default=None,
        alias="tipoRed",
        description="Network type of the station, if available.",
    )
    id_occupancy_desc: int | None = Field(
        default=None,
        alias="idOcupacionDESC",
        description="Descending occupancy identifier, if available.",
    )
    id_occupancy_asc: int | None = Field(
        default=None,
        alias="idOcupacionASC",
        description="Ascending occupancy identifier, if available.",
    )
    airport: bool | None = Field(
        default=None,
        alias="aeropuerto",
        description="Whether the station serves an airport, if known.",
    )


class CercaniasStation(CamelCaseModel, frozen=True):
    """Represents a Cercanias station.

    Attributes:
        id: Numeric Cercanias station identifier.
        name: Human-readable station name.
        lat: Latitude of the station.
        lon: Longitude of the station.
        line_ids: Identifiers of the lines serving the station.
    """

    id: int = Field(description="Numeric Cercanias station identifier.")
    name: str = Field(description="Human-readable station name.")
    lat: float = Field(description="Latitude of the station.")
    lon: float = Field(description="Longitude of the station.")
    line_ids: Sequence[str] = Field(
        default_factory=list,
        description="Identifiers of the lines serving the station.",
    )
