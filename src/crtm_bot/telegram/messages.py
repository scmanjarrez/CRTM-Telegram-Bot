
HELP = (
    f"Esto es lo que puedo hacer por ti:\n\n"
    f"❔ /menu - {HELP_CMD['menu']}\n\n"
    f"❔ /tiempo - {HELP_CMD['tiempo']}\n"
    f"❔ /bici <code>&lt;nombre/número&gt;</code> - {HELP_CMD['bici']}\n"
    f"❔ /metro <code>&lt;nombre&gt;</code> - {HELP_CMD['metro']}\n"
    f"❔ /cercanias <code>&lt;nombre&gt;</code> - {HELP_CMD['cercanias']}\n"
    f"❔ /emt <code>&lt;nombre/número&gt;</code> - {HELP_CMD['emt']}\n"
    f"❔ /interurbano <code>&lt;nombre/número&gt;</code> - "
    f"{HELP_CMD['interurbano']}\n"
    f"❕ <b>Nota:</b> Sólo debes dar una parte del nombre y "
    f"te sugeriré coincidencias.\n\n"
    f"❔ /favoritos - {HELP_CMD['favoritos']}\n"
    f"❔ /renombrar - {HELP_CMD['renombrar']}\n\n"
    f"❔ /start - {HELP_CMD['start']}\n"
    f"❔ /ayuda - {HELP_CMD['ayuda']}\n"
    f"❔ /sugerir - {HELP_CMD['sugerir']}\n"
    f"❔ /informar - {HELP_CMD['informar']}\n"
    f"❔ /donar - {HELP_CMD['donar']}\n"
    f"❔ /borrar - {HELP_CMD['borrar']}\n"
    f"❕ <b>Nota:</b> También puedes usarme en modo inline de esta forma: "
    f"@crtmadrid_bot <code>transporte</code> <code>texto</code>.\n"
    f"- <b>transporte</b>: puede ser bici, metro, cercanias, emt o interurbano\n"
    f"- <b>texto</b>: puede ser un nombre o número de parada en caso de "
    f"bici, emt o interubano"
)

RE = {
    "line": re.compile(r"(Línea) (.*):"),
    "dest": re.compile(r"(Destino:) (.*)"),
    "time": re.compile(r"(Tiempo\(s\):) (.*)"),
}

OCCUP = {
    0: "Baja",
    1: "Media",
    2: "Alta",
    3: "No disponible",
}

def text_weather():
    data = weather()
    msg = [
        f"<b>Clima en este momento</b>\n"
        f"- Resumen: <code>{data['now']['summ']}</code>\n",
        f"- Temperatura: <code>{data['now']['temp']}ºC</code>\n",
        f"- Humedad: <code>{data['now']['hum']}%</code>\n",
        f"- Probabilidad de lluvia: <code>{data['now']['rain']}%</code>\n",
    ]
    msg.append("\n<b>Clima en las próximas horas</b>\n")
    for hour in data["hours"][0:9]:
        msg.append(
            f"- {hour['hour']}, <code>{hour['summ']} "
            f"({hour['temp']}ºC, {hour['hum']}%, "
            f"{hour['rain']}%)</code>\n"
        )
    msg.append("\n<b>Clima en los próximos días</b>\n")
    for day in data["days"][0:9]:
        msg.append(
            f"- {day['day']}, <code>{day['summ']} "
            f"({day['tempmin']}-{day['tempmax']}ºC, "
            f"{day['hum']}%, {day['rain']}%)</code>\n"
        )
    return msg


def text_bici(stop, stop_id):
    msg = [f"Estadísticas de estación <b>{stop}</b>\n\n"]
    data = bici(stop_id)
    if data is not None:
        if data and data["data"]:
            info = data["data"][0]
            state = "activa" if info["activate"] else "inactiva"
            msg.append(f"- <b>Estado</b>: <code>{state}</code>\n")
            addr = info["address"]
            if addr[-1] == ",":
                addr = addr[:-1]
            msg.append(f"- <b>Dirección</b>: <code>{addr}</code>\n")
            msg.append(
                f"- <b>Nivel ocupación</b>: <code>{OCCUP[info['light']]}"
                f"</code>\n"
            )
            total = info["total_bases"]
            msg.append(
                f"- <b>Bicis</b>: <code>{info['dock_bikes']}/{total}</code>\n"
            )
            msg.append(
                f"- <b>Anclajes</b>: <code>{info['free_bases']}/{total}"
                f"</code>\n"
            )
            msg.append(
                f"- <b>Anclajes reservados</b>: "
                f"<code>{info['reservations_count']}/{total}</code>\n"
            )
        else:
            msg.append("<b>No hay información disponible.</b>")
    else:
        msg.append(
            "<b>Debido a un error en el servicio de BiciMAD "
            "no es posible obtener información en estos momentos.</b>"
        )
    return msg


def text_metro(stop, stop_id):
    msg = [f"Tiempos en estación <b>{stop}</b>\n\n"]
    data = metro(stop_id)
    if data is not None:
        if data:
            for line in sorted(data, key=sort_line):
                msg.append(f"<b>Línea {line}:</b>\n")
                for platf, info in data[line].items():
                    msg.append(
                        f"- Destino: <code>{info['direction']} "
                        f"(Andén {platf})</code>\n"
                    )
                    msg.append(
                        f"- Tiempo(s): "
                        f"<code>{', '.join(info['times'])}</code>"
                        f"\n\n"
                    )
        else:
            msg.append("<b>No hay tiempos disponibles.</b>")
    else:
        msg.append(
            "<b>Debido a un error en el servicio de metro "
            "no es posible obtener información en estos momentos.</b>"
        )
    return msg


def text_cercanias(stop, stop_id):
    msg = [f"Tiempos en estación <b>{stop}</b>\n\n"]
    data = cercanias(stop_id)
    if data is not None:
        if data:
            for line in sorted(data, key=sort_line):
                msg.append(f"<b>Línea {line}:</b>\n")
                for direction, info in data[line].items():
                    msg.append(
                        f"- Destino: <code>{direction} "
                        f"(Vía {info[0][0]})</code>\n"
                    )
                    times = []
                    for train in info:
                        time = "Llegando"
                        if train[1] > 60:
                            if train[1] > 3600:
                                time = (
                                    f"{train[1] // 3600}:"
                                    f"{(train[1] % 3600) // 60:02}h"
                                )
                            else:
                                time = f"{train[1] // 60}min"
                        times.append(time)
                    msg.append(
                        f"- Tiempo(s): <code>{', '.join(times)}</code>\n\n"
                    )
        else:
            msg.append("<b>No hay tiempos disponibles.</b>")
    else:
        msg.append(
            "<b>Debido a un error en el servicio de renfe "
            "no es posible obtener información en estos momentos.</b>"
        )
    return msg


def text_bus(transport, stop, stop_id):
    msg = [
        f"Tiempos en parada <b>{stop} "
        f"({stop_id.replace(PREFIX[transport], '')})</b>\n\n"
    ]
    data = bus(transport, stop_id)
    if data is not None:
        if data:
            for line in sorted(data, key=sort_line):
                msg.append(f"<b>Línea {line}:</b>\n")
                msg.append(f"- Destino: <code>{data[line]['name']}</code>\n")
                msg.append(
                    f"- Tiempo(s): "
                    f"<code>{', '.join(data[line]['times'])}</code>"
                    f"\n\n"
                )
        else:
            msg.append("<b>No hay tiempos disponibles.</b>")
    else:
        msg.append(
            "<b>Debido a un error en el servicio de EMT "
            "no es posible obtener información en estos momentos.</b>"
        )
    return msg

def text_transport(transport, index):
    stop, stop_id = transport_info(transport, index)
    if transport == "bici":
        msg = text_bici(stop, stop_id)
    elif transport == "metro":
        msg = text_metro(stop, stop_id)
    elif transport == "cerc":
        msg = text_cercanias(stop, stop_id)
    else:
        msg = text_bus(transport, stop, stop_id)
    return msg, stop_id

def reformat(text):
    text = RE["line"].sub(r"<b>\1 \2</b>:", text)
    text = RE["dest"].sub(r"\1 <code>\2</code>", text)
    text = RE["time"].sub(r"\1 <code>\2</code>", text)
    return text

def sort_lines(line):
    if line.isdigit():
        return False, int(line)
    return True, line



def sort_line(s):
    numeric = "".join(filter(str.isdigit, s))
    alpha = "".join(filter(str.isalpha, s))
    num = int(numeric) if numeric else 0
    return (num, alpha)


def sort_cerc_lines(line):
    return int(line[1:])