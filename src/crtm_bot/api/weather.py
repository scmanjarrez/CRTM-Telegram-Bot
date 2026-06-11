from datetime import datetime


def weather_info(data):
    res = {
        "summ": data["summary"],
        "hum": f"{round(data['humidity'])}",
        "rain": (
            "0"
            if data["precipProbability"] is None
            else round(data["precipProbability"] * 100)
        ),
    }
    if "temperature" in data:
        res["temp"] = f"{data['temperature']:.1f}"
        if "unixTime" in data:
            res["hour"] = datetime.fromtimestamp(data["unixTime"]).strftime(
                "%H:%M"
            )
    else:
        res["tempmin"] = f"{data['tempMin']:.1f}"
        res["tempmax"] = f"{data['tempMax']:.1f}"
        res["day"] = datetime.fromtimestamp(data["unixTime"]).strftime("%d/%m")
    return res


def weather():
    get = req.get(
        f"{end.URL['weather']}",
        params={
            "lat": 40.49,
            "lng": -3.68,
            "appId": "mad",
            "lang": "es",
        },
        headers=end.headers(),
    )
    data = get.json()
    info = {
        "now": weather_info(data["nowData"]),
        "hours": [
            weather_info(hour) for hour in data["nextHoursData"]["list"]
        ],
        "days": [weather_info(day) for day in data["nextDaysData"]["list"]],
    }
    return info
