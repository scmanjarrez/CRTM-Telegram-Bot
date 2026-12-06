"""Pure builders of the weather view inline keyboard.

No database, network or Telegram update access happens here.
"""

from telegram import InlineKeyboardMarkup

from crtm_bot.telegram import callback_data as cb
from crtm_bot.telegram.markup.common import build_markup, update_button


def weather_kb() -> InlineKeyboardMarkup:
    """Build the weather view keyboard.

    Returns:
        Keyboard with a single refresh button.
    """
    return build_markup([[update_button(cb.weather())]])
