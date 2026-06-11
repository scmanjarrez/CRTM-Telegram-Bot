from collections import defaultdict

import anyio
import ijson  # pyright: ignore[reportMissingTypeStubs]

from crtm_bot import config
from crtm_bot.private import bicimad_api, mbc_api, metro_api
from crtm_bot.schemas import (
    BUS_TYPES,
    AppCache,
    BiciMadCache,
    BiciMadStation,
    BusCache,
    BusStation,
    CercaniasCache,
    CercaniasInitialMap,
    CercaniasLineMap,
    CercaniasStation,
    MetroCache,
    MetroInitialMap,
    MetroLineMap,
    MetroStation,
)
from crtm_bot.telegram import bot


def index(transport, stop_id):
    if transport == "bici":
        return DATA["proc"][transport]["stopids"].index(int(stop_id))
    return DATA["proc"][transport]["index"][stop_id]


def stop_data(transport, index, inline=False):
    stop, stop_id = transport_info(transport, index)
    prefix = "time_cli"
    if inline:
        prefix = "time_inline"
    if transport in PREFIX.keys():
        stop = f"{stop} ({stop_id.replace(PREFIX[transport], '')})"
    return (stop, f"{prefix}_{transport}_{index}")


def stopname_matches(transport, stopnames, inline=False):
    stops = list(enumerate(DATA["proc"][transport]["names"]))
    for word in stopnames:
        stops = [
            (index, stop)
            for index, stop in stops
            if normalize(word) in normalize(stop)
        ]
    if transport == "metro":
        uniq = {stop: idx for idx, stop in stops}
        return [
            stop_data(transport, index, inline) for _, index in uniq.items()
        ]
    return [stop_data(transport, index, inline) for index, _ in stops]


def stopnumber_match(transport, stopnumber):
    match = False
    for idx, stop_id in enumerate(DATA["proc"][transport]["ids"]):
        if transport == "bici":
            cmp = stopnumber
        else:
            cmp = f"{PREFIX[transport]}{stopnumber}"
        if cmp == stop_id:
            match = True
            break
    return match, idx


async def download_api_data(context: bot.CustomContext | None = None) -> None:
    if context is not None:
        bicimad_api_manager = context.bot_data["bicimad_api"]
        mbc_api_manager = context.bot_data["mbc_api"]
    else:
        bicimad_api_manager = bicimad_api.BiciMadApiManager()
        mbc_api_manager = mbc_api.MbcApiManager()

    response = await mbc_api_manager.download_latest_mbc_data()
    # response = await metro_api_manager.download_latest_metro_data()
    # response = await bicimad_api_manager.download_latest_bicimad_data()
    breakpoint()

    # # --- cercanias
    # config.FILES.raw_data.cercanias.parent.mkdir(exist_ok=True)
    # get = await api.download_latest_cercanias_data()
    # if get.status_code != 200:
    #     return

    # data = parse_cerc_data(get.json())
    # with cerc_path.open("w") as f:
    #     json.dump(data, f, indent=4, ensure_ascii=False)

    # data = parse_api_data(get.json())

    # async with httpx.AsyncClient() as client:
    #     # --- emt
    #     emt_path = Path(FILES["emt"])
    #     emt_path.parent.mkdir(exist_ok=True)
    #     get = end.download_emt()
    #     if get.status_code != 200:
    #         return

    #     data = parse_api_data(get.json())
    #     with emt_path.open("w") as f:
    #         json.dump(data, f, indent=4, ensure_ascii=False)

    #     # --- interurbanos
    #     urb_path = Path(FILES["urb"])
    #     get = end.download_urb()
    #     if get.status_code != 200:
    #         return

    # # --- bicimad
    # with urb_path.open("w") as f:
    #     json.dump(data, f, indent=4, ensure_ascii=False)
    # bici_path = Path(FILES["bici"])
    # get = end.download_bici()
    # if get.status_code != 200:
    #     return

    # data = parse_bici_data(get.json())
    # with bici_path.open("w") as f:
    #     json.dump(data, f, indent=4, ensure_ascii=False)


async def _load_bicimad_raw_data() -> BiciMadCache:
    station_id_map: dict[int, BiciMadStation] = {}
    name_map: dict[str, BiciMadStation] = {}

    async with await anyio.open_file(
        config.FILES.raw_data.bicimad, mode="rb"
    ) as f:
        async for station_id, raw_data in ijson.kvitems_async(f, ""):
            station = BiciMadStation(id=station_id, name=raw_data["name"])
            station_id_map[station_id] = station
            name_map[station.name] = station

    return BiciMadCache(
        station_id_map=station_id_map,
        name_map=name_map,
    )


async def _load_metro_raw_data() -> MetroCache:
    station_id_map: dict[int, MetroStation] = {}
    name_map: dict[str, MetroStation] = {}
    initial_map: MetroInitialMap = defaultdict(list)
    line_map: MetroLineMap = defaultdict(lambda: defaultdict(list))

    async with await anyio.open_file(
        config.FILES.raw_data.metro, mode="rb"
    ) as f:
        async for raw_data in ijson.items_async(
            f, "red.estaciones.estacion.item"
        ):
            station = MetroStation(**raw_data)
            station_id_map[station.id] = station
            name_map[station.name] = station
            initial = station.name[0]
            initial_map[initial].append(station)
            line_map[station.linea][initial].append(station)

    return MetroCache(
        station_id_map=station_id_map,
        name_map=name_map,
        initial_map=dict(initial_map),
        line_map={line: dict(initial) for line, initial in line_map.items()},
    )


async def _load_cercanias_raw_data() -> CercaniasCache:
    station_id_map: dict[int, CercaniasStation] = {}
    name_map: dict[str, CercaniasStation] = {}
    initial_map: CercaniasInitialMap = defaultdict(list)
    line_map: CercaniasLineMap = defaultdict(lambda: defaultdict(list))

    async with await anyio.open_file(
        config.FILES.raw_data.cercanias, mode="rb"
    ) as f:
        async for raw_data in ijson.items_async(f, "item"):
            station = CercaniasStation(**raw_data)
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


async def _load_bus_raw_data(bus_type: BUS_TYPES) -> BusCache:
    station_id_map: dict[str, BusStation] = {}
    name_map: dict[str, BusStation] = {}
    prefix = "CRTM_par_" if bus_type == "interurbanos" else "EMT_"
    async with await anyio.open_file(
        getattr(config.FILES.raw_data, bus_type), mode="rb"
    ) as f:
        async for station_id, raw_data in ijson.kvitems_async(f, "station"):
            station = BusStation(
                **raw_data, id=station_id.removeprefix(prefix)
            )
            station_id_map[station_id] = station
            name_map[station.name] = station

    return BusCache(station_id_map=station_id_map, name_map=name_map)


async def load_cache() -> AppCache:
    """Update transport data and cache."""
    await download_api_data()

    bicimad_cache = await _load_bicimad_raw_data()
    metro_cache = await _load_metro_raw_data()
    cercanias_cache = await _load_cercanias_raw_data()
    emt_cache = await _load_bus_raw_data("emt")
    interurbanos_cache = await _load_bus_raw_data("interurbanos")

    return AppCache(
        bicimad=bicimad_cache,
        metro=metro_cache,
        cercanias=cercanias_cache,
        emt=emt_cache,
        interurbanos=interurbanos_cache,
    )
