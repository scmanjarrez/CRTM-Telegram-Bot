"""Configuration management for the CRTM Telegram Bot."""

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

CONFIG = {}
STATE = {}
LOGOS_URL = (
    "https://raw.githubusercontent.com/"
    "scmanjarrez/CRTM-Telegram-Bot/master/logos"
)
CMD_TRANS = {
    "bici": ("bici", "estación"),
    "metro": ("metro", "estación"),
    "cercanias": ("cerc", "estación"),
    "emt": ("emt", "parada"),
    "interurbano": ("urb", "parada"),
    "type_bus": ("emt", "urb"),
}
PREFIX = {
    "emt": "EMT_",
    "urb": "CRTM_par_8_",
}
SESSION_TOKEN_EXPIRATION_MARGIN = 300
REQUEST_TIMEOUT = 15


@dataclass(frozen=True)
class EphemeralConfig:
    """Paths to ephemeral configuration files."""

    mbc_refresh_token = Path("config/mbc_refresh_token")
    bicimad_session_token = Path("config/bicimad_session_token")


@dataclass(frozen=True)
class RawDataConfig:
    """Paths to raw data files."""

    bicimad = Path("data/bicimad.json")
    metro = Path("data/metro.json")
    cercanias = Path("data/cercanias.json")
    emt = Path("data/emt.json")
    interurbanos = Path("data/interurbanos.json")


@dataclass(frozen=True)
class FileConfig:
    """Paths to bot's important files."""

    database = Path("config/crtm.db")
    configuration = Path("config/config.toml")
    temp_api = EphemeralConfig()
    raw_data = RawDataConfig()


FILES = FileConfig()


@dataclass(frozen=True)
class BotConfig:
    """Bot configuration."""

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    enable_webhooks: bool
    webhook_url: str


@dataclass(frozen=True)
class TelegramConfig:
    """Telegram bot configuration."""

    token: str
    admin_ids: list[int]


@dataclass(frozen=True)
class ApiConfig:
    """CRTM cloud API configuration."""

    metro_api_certificate: Path
    mbc_api_key: str
    mbc_api_certificate: str
    mbc_api_client_id: str
    mbc_api_gmp_id: str
    bicimad_api_key: str
    bicimad_api_client_id: str


@dataclass(frozen=True)
class AppConfig:
    """Complete application configuration."""

    bot: BotConfig
    telegram: TelegramConfig
    api: ApiConfig


@lru_cache
def load_config() -> AppConfig:
    """Load and parse application config from a TOML file."""
    with FILES.configuration.open("rb") as f:
        raw = tomllib.load(f)

    return AppConfig(
        bot=BotConfig(
            log_level=raw["bot-settings"]["log-level"].upper(),
            enable_webhooks=raw["bot-settings"]["enable-webhooks"],
            webhook_url=raw["bot-settings"]["webhook-url"],
        ),
        telegram=TelegramConfig(
            token=raw["telegram-settings"]["token"],
            admin_ids=raw["telegram-settings"]["admin-ids"],
        ),
        api=ApiConfig(
            metro_api_certificate=Path(
                raw["api-settings"]["metro-api-certificate"]
            ),
            mbc_api_key=raw["api-settings"]["mbc-api-key"],
            mbc_api_certificate=raw["api-settings"]["mbc-api-certificate"],
            mbc_api_client_id=raw["api-settings"]["mbc-api-client-id"],
            mbc_api_gmp_id=raw["api-settings"]["mbc-api-gmp-id"],
            bicimad_api_key=raw["api-settings"]["bicimad-api-key"],
            bicimad_api_client_id=raw["api-settings"]["bicimad-api-client-id"],
        ),
    )
