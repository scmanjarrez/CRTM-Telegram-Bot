"""Static text messages sent by the Telegram bot.

Holds the command descriptions, the help message, the privacy policy and
the donation text. Dynamic messages are built in the formatters module.
"""

from collections.abc import Mapping
from typing import Final

HELP_CMD: Mapping[str, str] = {
    "start": "Inicia el bot (obligatorio la primera vez)",
    "menu": "Menú interactivo",
    "tiempo": "Información sobre el tiempo",
    "bici": "Estadísticas de la estación de bicimad",
    "metro": "Tiempos de la estación de metro",
    "cercanias": "Tiempos de la estación de cercanías",
    "emt": "Tiempos de la parada de autobuses",
    "interurbano": "Tiempos de la parada de interurbano",
    "cerca": "Paradas cercanas a tu ubicación",
    "linea": "Paradas de una línea de autobús",
    "planos": "Planos de transporte",
    "tarifas": "Billetes y abonos",
    "favoritos": "Lista de favoritos",
    "renombrar": "Renombrar un favorito",
    "ayuda": "Lista de comandos",
    "sugerir": "Enviar una sugerencia",
    "informar": "Informar sobre un problema",
    "donar": "Hacer un donativo (ko-fi)",
    "borrar": "Elimina toda la información sobre ti",
}
"""Short description of each bot command, indexed by command name."""

HELP: str = (
    "Esto es lo que puedo hacer por ti:\n\n"
    "📱 Abre la <b>app</b> con el botón de menú del chat (junto al campo "
    "de texto) para navegar por líneas, paradas, mapa y favoritos.\n\n"
    f"❔ /menu - {HELP_CMD['menu']}\n\n"
    f"❔ /tiempo - {HELP_CMD['tiempo']}\n"
    f"❔ /bici <code>&lt;nombre/número&gt;</code> - {HELP_CMD['bici']}\n"
    f"❔ /metro <code>&lt;nombre&gt;</code> - {HELP_CMD['metro']}\n"
    f"❔ /cercanias <code>&lt;nombre&gt;</code> - {HELP_CMD['cercanias']}\n"
    f"❔ /emt <code>&lt;nombre/número&gt;</code> - {HELP_CMD['emt']}\n"
    f"❔ /interurbano <code>&lt;nombre/número&gt;</code> - "
    f"{HELP_CMD['interurbano']}\n"
    "❕ <b>Nota:</b> Sólo debes dar una parte del nombre y "
    "te sugeriré coincidencias.\n\n"
    f"❔ /cerca - {HELP_CMD['cerca']}\n"
    f"❔ /linea <code>&lt;código&gt;</code> - {HELP_CMD['linea']}\n"
    f"❔ /planos - {HELP_CMD['planos']}\n"
    f"❔ /tarifas - {HELP_CMD['tarifas']}\n\n"
    f"❔ /favoritos - {HELP_CMD['favoritos']}\n"
    f"❔ /renombrar - {HELP_CMD['renombrar']}\n\n"
    f"❔ /start - {HELP_CMD['start']}\n"
    f"❔ /ayuda - {HELP_CMD['ayuda']}\n"
    f"❔ /sugerir - {HELP_CMD['sugerir']}\n"
    f"❔ /informar - {HELP_CMD['informar']}\n"
    f"❔ /donar - {HELP_CMD['donar']}\n"
    f"❔ /borrar - {HELP_CMD['borrar']}\n"
    "❕ <b>Nota:</b> También puedes usarme en modo inline de esta forma: "
    "@crtmadrid_bot <code>transporte</code> <code>texto</code>.\n"
    "- <b>transporte</b>: puede ser bici, metro, cercanias, emt o "
    "interurbano\n"
    "- <b>texto</b>: puede ser un nombre o número de parada en caso de "
    "bici, emt o interubano"
)
"""Help message listing every command and the inline mode usage."""

PRIVACY: str = (
    "This bot collects and stores the <code>USER ID</code> "
    "to function correctly. The <code>USER ID</code> is used exclusively "
    "for storing user's favorite stations. It is not used for any other "
    "purposes. The location sent to find nearby stops is used only at the "
    "time of the request; it is not stored or logged. "
    "The mini app sends your location to the server only to compute "
    "nearby stops; it is not stored or logged. "
    "For those interested in auditing the bot's code, the "
    "source code is available at: "
    "https://github.com/scmanjarrez/CRTM-Telegram-Bot. "
    "If you do not consent to this policy, you may use the /stop command "
    "to have your information removed from the bot's records."
)
"""Privacy policy text describing how the user data is handled."""

DONATE: str = "Puedes comprarme un café en https://ko-fi.com/zuzumebachi 😊"
"""Donation message with the link to the author's ko-fi page."""

NOT_STARTED: Final = (
    "Es necesario iniciar el bot con /start antes de continuar."
)
"""Reminder asking the user to start the bot with /start."""
