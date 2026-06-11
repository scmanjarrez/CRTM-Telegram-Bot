import json
from collections import defaultdict

import anyio
import httpx
import ijson

from crtm_bot import config
from crtm_bot.private import api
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


def bici(stop_id):
    try:
        get = end.get_bici(stop_id)
    except req.exceptions.ReadTimeout:
        return None
    else:
        return get.json()


def cercanias(stop_id):
    try:
        get = end.get_cercanias(stop_id)
    except req.exceptions.ReadTimeout:
        return None
    else:
        if get.text in (
            "Rate exceeded.",
            "Error: could not handle the request\n",
        ):
            return None
        data = get.json()
        if "code" in data:
            return None
        info = {}
        for train in data["stopRoutesSimpleRealTimesList"]:
            if train["hi"] not in info:
                info[train["hi"]] = {}
            if train["h"] not in info[train["hi"]]:
                info[train["hi"]][train["h"]] = []
            info[train["hi"]][train["h"]].append((train["p"], train["s"]))
        return info


def metro(stop_id):
    try:
        get = end.get_metro(stop_id)
    except req.exceptions.ReadTimeout:
        return None
    else:
        soup = BeautifulSoup(get.text, "lxml-xml")
        data = soup.find_all("Vtelindicadores")
        info = {}
        for train in data:
            line = train.find("linea")
            if line is not None:
                if line.text not in info:
                    info[line.text] = {}
                platform = train.find("anden").text
                info[line.text][platform] = {
                    "direction": train.find("sentido").text
                }
                prev = datetime.fromisoformat(
                    train.find("fechaHoraEmisionPrevision").text
                )
                now = datetime.now(prev.tzinfo)
                minutes_passed = (now - prev).seconds // 60
                next1 = train.find("proximo")
                next2 = train.find("siguiente")
                times = []
                if next1 is not None and next1.text:
                    if next1.text == "0":
                        if minutes_passed < 1:
                            times.append("Llegando")
                        else:
                            times.append("A la espera de previsión")
                    else:
                        times.append(f"{next1.text}min")
                if next2 is not None and next2.text:
                    if next2.text == "0":
                        if minutes_passed < 1:
                            times.append("Llegando")
                        else:
                            times.append("A la espera de previsión")
                    else:
                        times.append(f"{next2.text}min")
                if not times:
                    times.append("No disponible")
                info[line.text][platform]["times"] = times
        return info


def parse_bici_data(data):
    names = {}
    for station in data["data"]:
        names[station["number"]] = {
            "id": station["id"],
            "name": station["name"],
        }
    return names


def parse_cerc_data(data):
    names = []
    for station in data:
        stop = {
            "id": station["s"]["h"],
            "name": station["s"]["n"],
            "lineIds": list(set([s["n"][:2] for s in station["r"]])),
        }
        names.append(stop)
    return names


def transport_info(transport, index):
    ids = "ids"
    if transport == "bici":
        ids = "stopids"
    return (
        DATA["proc"][transport]["names"][int(index)],
        DATA["proc"][transport][ids][int(index)],
    )




