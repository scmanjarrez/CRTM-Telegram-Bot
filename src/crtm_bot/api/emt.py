def bus(transport, stop_id):
    try:
        get = end.get_bus(transport, stop_id)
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
        for bs in data["rtl"]:
            times = []
            for binfo in bs["l"]:
                time = "Llegando"
                if binfo["s"] > 60:
                    if binfo["s"] > 3600:
                        time = (
                            f"{binfo['s'] // 3600}:"
                            f"{(binfo['s'] % 3600) // 60:02}h"
                        )
                    else:
                        time = f"{binfo['s'] // 60}min"
                times.append(time)
            bid = DATA["raw"][transport]["line"][bs["r"]]["id"]
            info[bid] = {}
            info[bid]["name"] = bs["h"]
            info[bid]["times"] = times
        return info

def parse_api_data(data, fill=None):
    names = fill
    if names is None:
        names = {"station": {}, "line": {}}
    for el in data["elements"]:
        if el["r"]["n"] not in names["line"]:
            names["line"][el["r"]["i"]] = {}
            names["line"][el["r"]["i"]]["id"] = el["r"]["h"]
            names["line"][el["r"]["i"]]["name"] = el["r"]["n"]
        for sts in el["sts"]:
            if sts["i"] not in names["station"]:
                names["station"][sts["i"]] = {}
                names["station"][sts["i"]]["name"] = sts["n"]
                names["station"][sts["i"]]["lineIds"] = data["uiStopIndexes"][
                    sts["i"]
                ]
    return names


def transport_lines(transport):
    for idx, (station, info) in enumerate(
        DATA["raw"][transport]["station"].items()
    ):
        DATA["proc"][transport]["index"][station] = idx
        DATA["proc"][transport]["names"].append(info["name"])
        DATA["proc"][transport]["ids"].append(station)