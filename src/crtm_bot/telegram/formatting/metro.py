"""Format Metro station arrival times as Telegram HTML."""

from datetime import datetime, timedelta

from crtm_bot.apis.metro.schemas import MetroArrivals, MetroTrainTime
from crtm_bot.domain.line_order import bus_line_key
from crtm_bot.telegram.formatting.common import NO_TIMES


def _metro_time(
    minutes: int | None,
    train: MetroTrainTime,
    now: datetime | None,
) -> str:
    """Format the waiting time of a Metro train.

    Args:
        minutes: Minutes until the train arrives, if known.
        train: Train estimate the minutes belong to.
        now: Reference time, or None to use the current time.

    Returns:
        'Llegando' for trains about to arrive, the minutes remaining,
        'A la espera de previsión' when a zero estimate is stale, or
        'No disponible' when the estimate is unknown.
    """
    if minutes is None:
        return "No disponible"
    if minutes != 0:
        return f"{minutes}min"
    reference = now or datetime.now(tz=train.emitted_at.tzinfo)
    if reference - train.emitted_at < timedelta(minutes=1):
        return "Llegando"
    return "A la espera de previsión"


def format_metro(
    name: str,
    data: MetroArrivals,
    now: datetime | None = None,
) -> str:
    """Format the arrival times of a Metro station for Telegram.

    Groups the trains by line and platform, ordering numeric lines first.

    Args:
        name: Display name of the station.
        data: Arrival estimates for the station.
        now: Reference time used to judge zero-minute estimates, or None
            to use the current time.

    Returns:
        HTML message with the arrival times grouped by line.
    """
    lines = [f"Tiempos en estación <b>{name}</b>", ""]
    if not data.trains:
        return "\n".join([*lines, NO_TIMES])
    grouped: dict[str, dict[str, list[MetroTrainTime]]] = {}
    for train in data.trains:
        platforms = grouped.setdefault(train.line, {})
        platforms.setdefault(train.platform, []).append(train)
    for line in sorted(grouped, key=bus_line_key):
        lines.append(f"<b>Línea {line}:</b>")
        for platform, trains in grouped[line].items():
            times: list[str] = []
            for train in trains:
                times.append(_metro_time(train.next_minutes, train, now))
                if train.following_minutes is not None:
                    times.append(
                        _metro_time(train.following_minutes, train, now)
                    )
            lines.append(
                f"- Destino: <code>{trains[0].direction} "
                f"(Andén {platform})</code>"
            )
            lines.append(f"- Tiempo(s): <code>{', '.join(times)}</code>")
            lines.append("")
    return "\n".join(lines)
