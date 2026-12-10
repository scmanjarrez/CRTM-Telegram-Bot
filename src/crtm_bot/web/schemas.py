"""Data transfer objects for the JSON API.

Pure data models shared by the web API routes. No logic and no I/O.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import Field

from crtm_bot.domain.stations import CamelCaseModel
from crtm_bot.domain.transport import Transport


class MeDto(CamelCaseModel, frozen=True):
    """Identity of the authenticated user.

    Attributes:
        id: Telegram user identifier.
        first_name: First name of the user.
        is_admin: Whether the user has administrator rights.
    """

    id: int = Field(description="Telegram user identifier.")
    first_name: str = Field(description="First name of the user.")
    is_admin: bool = Field(description="Whether the user is an admin.")


class TransportDto(CamelCaseModel, frozen=True):
    """Transport network available in the bot.

    Attributes:
        id: Transport network identifier.
        label: Human-readable transport label.
        has_lines: Whether the transport exposes lines.
    """

    id: Transport = Field(description="Transport network identifier.")
    label: str = Field(description="Human-readable transport label.")
    has_lines: bool = Field(description="Whether the transport has lines.")


class StationRefDto(CamelCaseModel, frozen=True):
    """Transport-agnostic reference to a station or stop.

    Attributes:
        transport: Transport network of the station.
        station_id: Identifier of the station within its network.
        name: Human-readable station name.
    """

    transport: Transport = Field(description="Transport network of the stop.")
    station_id: str = Field(description="Station identifier in its network.")
    name: str = Field(description="Human-readable station name.")


class LinesDto(CamelCaseModel, frozen=True):
    """List of line identifiers.

    Attributes:
        lines: Line identifiers.
    """

    lines: list[str] = Field(description="Line identifiers.")


class StationsDto(CamelCaseModel, frozen=True):
    """List of station references.

    Attributes:
        stations: Station references.
    """

    stations: list[StationRefDto] = Field(description="Station references.")


class SearchDto(CamelCaseModel, frozen=True):
    """Result of a station search.

    Attributes:
        results: Stations matching the search query.
    """

    results: list[StationRefDto] = Field(
        description="Stations matching the search query."
    )


class StopDetailDto(CamelCaseModel, frozen=True):
    """Detailed information about a stop.

    Attributes:
        ref: Reference to the stop.
        lat: Latitude of the stop.
        lon: Longitude of the stop.
        lines: Lines serving the stop.
        is_favorite: Whether the stop is a favorite of the user.
        alias: User-defined alias of the stop, if any.
    """

    ref: StationRefDto = Field(description="Reference to the stop.")
    lat: float = Field(description="Latitude of the stop.")
    lon: float = Field(description="Longitude of the stop.")
    lines: list[str] = Field(description="Lines serving the stop.")
    is_favorite: bool = Field(description="Whether the stop is a favorite.")
    alias: str | None = Field(
        default=None, description="User-defined alias of the stop."
    )


class ArrivalDto(CamelCaseModel, frozen=True):
    """Single arrival forecast at a stop.

    Attributes:
        line: Line of the arriving vehicle.
        destination: Destination of the arriving vehicle.
        seconds: Seconds until arrival, if known.
        platform: Platform identifier, if known.
        realtime: Whether the forecast comes from real-time data.
    """

    line: str = Field(description="Line of the arriving vehicle.")
    destination: str = Field(description="Destination of the vehicle.")
    seconds: int | None = Field(
        default=None, description="Seconds until arrival, if known."
    )
    platform: str | None = Field(
        default=None, description="Platform identifier, if known."
    )
    realtime: bool = Field(description="Whether the forecast is real-time.")


class BiciDto(CamelCaseModel, frozen=True):
    """Availability of a BiciMad station near a stop.

    Attributes:
        active: Whether the station is in service.
        bikes: Number of bikes available.
        docks: Number of free docks.
        total: Total capacity of the station.
        address: Address of the station.
    """

    active: bool = Field(description="Whether the station is in service.")
    bikes: int = Field(description="Number of bikes available.")
    docks: int = Field(description="Number of free docks.")
    total: int = Field(description="Total capacity of the station.")
    address: str = Field(description="Address of the station.")


class StopArrivalsDto(CamelCaseModel, frozen=True):
    """Arrivals and bike availability for a stop.

    Attributes:
        ref: Reference to the stop.
        arrivals: Arrival forecasts at the stop.
        bici: Bike availability near the stop, if any.
        fetched_at: Moment the data was fetched.
    """

    ref: StationRefDto = Field(description="Reference to the stop.")
    arrivals: list[ArrivalDto] = Field(
        description="Arrival forecasts at the stop."
    )
    bici: BiciDto | None = Field(
        default=None, description="Bike availability near the stop."
    )
    fetched_at: datetime = Field(description="Moment the data was fetched.")


class NearbyRequest(CamelCaseModel, frozen=True):
    """Parameters of a nearby stops query.

    Attributes:
        lat: Latitude of the search center.
        lon: Longitude of the search center.
        radius_m: Search radius in meters.
        transports: Transport networks to include.
    """

    lat: float = Field(
        ge=-90, le=90, description="Latitude of the search center."
    )
    lon: float = Field(
        ge=-180, le=180, description="Longitude of the search center."
    )
    radius_m: int = Field(
        default=500,
        ge=50,
        le=5000,
        description="Search radius in meters.",
    )
    transports: list[Transport] = Field(
        min_length=1, description="Transport networks to include."
    )


class NearbyStopDto(CamelCaseModel, frozen=True):
    """Stop found by a nearby stops query.

    Attributes:
        ref: Reference to the stop.
        distance_m: Distance to the search center in meters.
        lat: Latitude of the stop.
        lon: Longitude of the stop.
        lines: Lines serving the stop.
    """

    ref: StationRefDto = Field(description="Reference to the stop.")
    distance_m: int = Field(description="Distance in meters to the center.")
    lat: float = Field(description="Latitude of the stop.")
    lon: float = Field(description="Longitude of the stop.")
    lines: list[str] = Field(description="Lines serving the stop.")


class NearbyDto(CamelCaseModel, frozen=True):
    """Stops found near a location.

    Attributes:
        stops: Stops ordered by distance.
    """

    stops: list[NearbyStopDto] = Field(description="Stops by distance.")


class MapStopsDto(CamelCaseModel, frozen=True):
    """Stops found inside the visible area of the map.

    Attributes:
        stops: Stops ordered by distance to the center of the area.
        truncated: Whether more stops matched than the response limit.
    """

    stops: list[NearbyStopDto] = Field(
        description="Stops ordered by distance to the area center."
    )
    truncated: bool = Field(
        description="Whether more stops matched than the response limit."
    )


class RouteMatchDto(CamelCaseModel, frozen=True):
    """Route matching a search query.

    Attributes:
        transport: Transport network of the route.
        route_id: Identifier of the route within its network.
        code: Public code of the route.
        name: Human-readable route name.
    """

    transport: Transport = Field(description="Transport network of route.")
    route_id: str = Field(description="Route identifier in its network.")
    code: str = Field(description="Public code of the route.")
    name: str = Field(description="Human-readable route name.")


class RouteMatchesDto(CamelCaseModel, frozen=True):
    """Routes matching a search query.

    Attributes:
        routes: Matching routes.
    """

    routes: list[RouteMatchDto] = Field(description="Matching routes.")


class RouteStopDto(CamelCaseModel, frozen=True):
    """Stop along a route variant.

    Attributes:
        id: Numeric stop identifier.
        name: Human-readable stop name.
        lat: Latitude of the stop.
        lon: Longitude of the stop.
    """

    id: int = Field(description="Numeric stop identifier.")
    name: str = Field(description="Human-readable stop name.")
    lat: float = Field(description="Latitude of the stop.")
    lon: float = Field(description="Longitude of the stop.")


class RouteVariantDto(CamelCaseModel, frozen=True):
    """One direction of a route.

    Attributes:
        direction: Direction identifier of the variant.
        headsign: Destination shown for this direction.
        stops: Stops served in this direction, in order.
    """

    direction: int = Field(description="Direction identifier of the variant.")
    headsign: str = Field(description="Destination shown for this direction.")
    stops: list[RouteStopDto] = Field(
        description="Stops served in this direction, in order."
    )


class RouteDto(CamelCaseModel, frozen=True):
    """Route with all its variants.

    Attributes:
        transport: Transport network of the route.
        route_id: Identifier of the route within its network.
        code: Public code of the route.
        name: Human-readable route name.
        variants: Directions of the route.
    """

    transport: Transport = Field(description="Transport network of route.")
    route_id: str = Field(description="Route identifier in its network.")
    code: str = Field(description="Public code of the route.")
    name: str = Field(description="Human-readable route name.")
    variants: list[RouteVariantDto] = Field(
        description="Directions of the route."
    )


class FavoriteDto(CamelCaseModel, frozen=True):
    """Favorite stop of the user.

    Attributes:
        ref: Reference to the favorite stop.
        alias: User-defined alias of the favorite.
    """

    ref: StationRefDto = Field(description="Reference to the favorite stop.")
    alias: str = Field(description="User-defined alias of the favorite.")


class FavoritesDto(CamelCaseModel, frozen=True):
    """List of favorite stops.

    Attributes:
        favorites: Favorite stops of the user.
    """

    favorites: list[FavoriteDto] = Field(description="Favorite stops.")


class FavoriteUpdate(CamelCaseModel, frozen=True):
    """Payload to update a favorite stop.

    Attributes:
        alias: New alias of the favorite, or None to clear it.
    """

    alias: str | None = Field(
        default=None,
        max_length=64,
        description="New alias of the favorite, or None to clear it.",
    )


class WeatherSnapshotDto(CamelCaseModel, frozen=True):
    """Weather conditions for one moment or day.

    Attributes:
        summary: Human-readable weather summary.
        humidity: Relative humidity in percent.
        precip_probability: Precipitation probability, 0-100 (integer).
        temperature: Temperature in degrees Celsius.
        temp_min: Minimum temperature in degrees Celsius.
        temp_max: Maximum temperature in degrees Celsius.
        unix_time: Unix timestamp of the snapshot.
        icon_id: Weather icon identifier, if provided.
        weather_condition_code: Weather condition code, if provided.
        felt_temperature: Perceived temperature in ºC, if provided.
        dew_point: Dew point temperature in ºC, if provided.
        pressure: Atmospheric pressure in hPa, if provided.
        uvi: UV index, if provided.
        clouds: Cloud cover in percent, if provided.
        visibility: Visibility in km, if provided.
        wind_bearing: Wind direction in degrees, if provided.
        wind_speed: Wind speed in km/h, if provided.
        wind_gust: Wind gust speed in km/h, if provided.
        rain: Rain amount in mm, if provided.
        snow: Snow amount in mm, if provided.
        sunrise_unix_time: Sunrise Unix timestamp (UTC), if provided.
        sunset_unix_time: Sunset Unix timestamp (UTC), if provided.
    """

    summary: str = Field(description="Human-readable weather summary.")
    humidity: float = Field(description="Relative humidity in percent.")
    precip_probability: float | None = Field(
        default=None,
        description="Precipitation probability in percent, 0-100 (integer).",
    )
    temperature: float | None = Field(
        default=None, description="Temperature in degrees Celsius."
    )
    temp_min: float | None = Field(
        default=None, description="Minimum temperature in degrees Celsius."
    )
    temp_max: float | None = Field(
        default=None, description="Maximum temperature in degrees Celsius."
    )
    unix_time: int | None = Field(
        default=None, description="Unix timestamp of the snapshot."
    )
    icon_id: str | None = Field(
        default=None,
        description="Weather icon identifier from the MBC API, if provided.",
    )
    weather_condition_code: str | None = Field(
        default=None,
        description="Weather condition code, if provided.",
    )
    felt_temperature: float | None = Field(
        default=None,
        description="Perceived temperature in ºC, if provided.",
    )
    dew_point: float | None = Field(
        default=None,
        description="Dew point temperature in ºC, if provided.",
    )
    pressure: float | None = Field(
        default=None,
        description="Atmospheric pressure in hPa, if provided.",
    )
    uvi: float | None = Field(
        default=None,
        description="UV index, if provided.",
    )
    clouds: float | None = Field(
        default=None,
        description="Cloud cover percentage, if provided.",
    )
    visibility: float | None = Field(
        default=None,
        description="Visibility in km, if provided.",
    )
    wind_bearing: float | None = Field(
        default=None,
        description=(
            "Wind direction in degrees (from where it blows), if provided."
        ),
    )
    wind_speed: float | None = Field(
        default=None,
        description="Wind speed in km/h, if provided.",
    )
    wind_gust: float | None = Field(
        default=None,
        description="Wind gust speed in km/h, if provided.",
    )
    rain: float | None = Field(
        default=None,
        description="Rain amount in mm, if provided.",
    )
    snow: float | None = Field(
        default=None,
        description="Snow amount in mm, if provided.",
    )
    sunrise_unix_time: int | None = Field(
        default=None,
        description="Sunrise Unix timestamp (UTC), if provided.",
    )
    sunset_unix_time: int | None = Field(
        default=None,
        description="Sunset Unix timestamp (UTC), if provided.",
    )


class WeatherDto(CamelCaseModel, frozen=True):
    """Weather forecast.

    Attributes:
        now: Current conditions.
        hours: Hourly forecast.
        days: Daily forecast.
    """

    now: WeatherSnapshotDto = Field(description="Current conditions.")
    hours: list[WeatherSnapshotDto] = Field(description="Hourly forecast.")
    days: list[WeatherSnapshotDto] = Field(description="Daily forecast.")


class FareItemDto(CamelCaseModel, frozen=True):
    """Single fare entry.

    Attributes:
        name: Name of the fare.
        price: Price of the fare as displayed.
        note: Additional note about the fare, if any.
    """

    name: str = Field(description="Name of the fare.")
    price: str = Field(description="Price of the fare as displayed.")
    note: str | None = Field(
        default=None, description="Additional note about the fare."
    )


class FareGroupDto(CamelCaseModel, frozen=True):
    """Group of related fares.

    Attributes:
        name: Name of the fare group.
        items: Fares within the group.
    """

    name: str = Field(description="Name of the fare group.")
    items: list[FareItemDto] = Field(description="Fares within the group.")


class FaresDto(CamelCaseModel, frozen=True):
    """Fare table of a transport network.

    Attributes:
        valid_from: Date from which the fares apply.
        source: Source of the fare information.
        groups: Fare groups.
    """

    valid_from: date = Field(description="Date from which the fares apply.")
    source: str = Field(description="Source of the fare information.")
    groups: list[FareGroupDto] = Field(description="Fare groups.")


class PlanDto(CamelCaseModel, frozen=True):
    """Transport plan or ticket option.

    Attributes:
        index: Position of the plan in the list.
        name: Human-readable plan name.
        kind: Kind of file that holds the plan.
        direct_url: Direct link to the plan, if available.
    """

    index: int = Field(description="Position of the plan in the list.")
    name: str = Field(description="Human-readable plan name.")
    kind: Literal["pdf", "image"] = Field(
        description="Kind of file that holds the plan."
    )
    direct_url: str | None = Field(
        default=None, description="Direct link to the plan, if available."
    )


class PlansDto(CamelCaseModel, frozen=True):
    """List of plans.

    Attributes:
        plans: Available plans.
    """

    plans: list[PlanDto] = Field(description="Available plans.")


class ErrorDto(CamelCaseModel, frozen=True):
    """Error returned by the JSON API.

    Attributes:
        error: Short error code or title.
        detail: Human-readable error description.
    """

    error: str = Field(description="Short error code or title.")
    detail: str = Field(description="Human-readable error description.")
