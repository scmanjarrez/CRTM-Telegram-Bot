"""Format the weather forecast as Telegram HTML."""

from datetime import datetime
from typing import Final
from zoneinfo import ZoneInfo

from crtm_bot.apis.mbc.weather_schemas import (
    WeatherResponse,
    WeatherSnapshot,
)

_FORECAST_ENTRIES: Final[int] = 9
"""Number of hourly and daily forecast entries shown."""


def _temp(value: float | None) -> str:
    """Format a temperature with one decimal.

    Args:
        value: Temperature in degrees Celsius, if provided.

    Returns:
        Temperature with one decimal, or '-' when it is missing.
    """
    return "-" if value is None else f"{value:.1f}"


def _rain(snapshot: WeatherSnapshot) -> int:
    """Return the rain probability of a weather snapshot as a percentage.

    Args:
        snapshot: Weather conditions to read the probability from.

    Returns:
        Rounded rain probability, or 0 when it is not provided.
    """
    if snapshot.precip_probability is None:
        return 0
    return round(snapshot.precip_probability * 100)


def _clock(unix_time: int | None, pattern: str, tz: ZoneInfo) -> str:
    """Format a Unix timestamp with a strftime pattern.

    Args:
        unix_time: Unix timestamp in seconds, if provided.
        pattern: strftime pattern used for the output.
        tz: Time zone used to express the local time.

    Returns:
        Formatted local time, or '--' when the timestamp is missing.
    """
    if unix_time is None:
        return "--"
    return datetime.fromtimestamp(unix_time, tz=tz).strftime(pattern)


def format_weather(data: WeatherResponse, tz: ZoneInfo) -> str:
    """Format the weather forecast for Telegram.

    Shows the current conditions, the next nine hours and the next nine
    days.

    Args:
        data: Weather forecast returned by the MBC API.
        tz: Time zone used to display the forecast times.

    Returns:
        HTML message with the three weather sections.
    """
    now = data.now_data
    lines = [
        "<b>Clima en este momento</b>",
        f"- Resumen: <code>{now.summary}</code>",
        f"- Temperatura: <code>{_temp(now.temperature)}ºC</code>",
        f"- Humedad: <code>{round(now.humidity)}%</code>",
        f"- Probabilidad de lluvia: <code>{_rain(now)}%</code>",
        "",
        "<b>Clima en las próximas horas</b>",
    ]
    lines += [
        f"- {_clock(hour.unix_time, '%H:%M', tz)}, "
        f"<code>{hour.summary} ({_temp(hour.temperature)}ºC, "
        f"{round(hour.humidity)}%, {_rain(hour)}%)</code>"
        for hour in data.next_hours_data.items[:_FORECAST_ENTRIES]
    ]
    lines += ["", "<b>Clima en los próximos días</b>"]
    for day in data.next_days_data.items[:_FORECAST_ENTRIES]:
        lines.append(
            f"- {_clock(day.unix_time, '%d/%m', tz)}, "
            f"<code>{day.summary} ({_temp(day.temp_min)}-"
            f"{_temp(day.temp_max)}ºC, {round(day.humidity)}%, "
            f"{_rain(day)}%)</code>"
        )
    return "\n".join(lines)
