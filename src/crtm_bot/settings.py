"""Load and validate the application settings from the TOML file."""

import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Annotated, ClassVar, Final, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    FilePath,
    HttpUrl,
    field_validator,
    model_validator,
)

from crtm_bot.paths import FILES

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
"""Logging levels accepted in the TOML configuration."""


def _upper(value: str) -> str:
    """Return the upper-case version of a string.

    Args:
        value: The raw string to normalize.

    Returns:
        The upper-case string.
    """
    return value.upper()


def _to_kebab(name: str) -> str:
    """Convert a snake_case attribute name to a kebab-case TOML key.

    Args:
        name: The snake_case Python attribute name.

    Returns:
        The kebab-case key used in the TOML file.
    """
    return name.replace("_", "-")


_SECTION_CONFIG: Final[ConfigDict] = ConfigDict(
    frozen=True,
    alias_generator=_to_kebab,
    populate_by_name=True,
)
"""Shared Pydantic config for TOML sections with kebab-case aliases."""


class BotConfig(BaseModel):
    """Bot configuration.

    Attributes:
        log_level: Logging verbosity, normalized to upper case.
        use_webhooks: Whether updates are received through webhooks.
        webhook_url: Public base URL; 'webhook_url_path' is appended to it
            to build the URL registered as the Telegram webhook.
        webhook_listen: Local address the HTTP server (webhook, API and web
            app) binds to.
        webhook_port: Local port the HTTP server (webhook, API and web app)
            listens on.
        webhook_url_path: URL path served by the webhook server.
        webhook_secret_token: Optional secret token checked on webhooks.
        timezone: IANA timezone name used for scheduled jobs.
        daily_update_hour: Hour of the day (0-23) for the daily update.
        daily_update_day: Weekday (0-6) for the daily update.
        catalog_ttl_days: Days before the transport catalog is refreshed.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    log_level: Annotated[LogLevel, BeforeValidator(_upper)] = Field(
        description="Logging verbosity, normalized to upper case.",
    )
    use_webhooks: bool = Field(
        description="Whether updates are received through webhooks.",
    )
    webhook_url: str = Field(
        description=(
            "Public base URL; the webhook URL path is appended to it to "
            "build the URL registered as the Telegram webhook."
        ),
    )
    webhook_listen: str = Field(
        default="127.0.0.1",
        description=(
            "Local address the HTTP server (webhook, API and web app)"
            " binds to."
        ),
    )
    webhook_port: int = Field(
        default=8080,
        ge=1,
        le=65535,
        description=(
            "Local port the HTTP server (webhook, API and web app) listens on."
        ),
    )
    webhook_url_path: str = Field(
        default="",
        description="URL path served by the webhook server.",
    )
    webhook_secret_token: str | None = Field(
        default=None,
        description="Optional secret token checked on incoming webhooks.",
    )
    timezone: str = Field(
        default="Europe/Madrid",
        description="IANA timezone name used for scheduled jobs.",
    )
    daily_update_hour: int = Field(
        default=5,
        ge=0,
        le=23,
        description="Hour of the day (0-23) for the daily update.",
    )
    daily_update_day: int = Field(
        default=0,
        ge=0,
        le=6,
        description=(
            "Weekday (0-6) for the daily update, following the PTB"
            " JobQueue.run_daily 'days' semantics: 0 is Sunday and"
            " 6 is Saturday."
        ),
    )
    catalog_ttl_days: int = Field(
        default=7,
        ge=1,
        description="Days before the transport catalog is refreshed.",
    )

    @field_validator("timezone")
    @classmethod
    def _check_timezone(cls, value: str) -> str:
        """Ensure the timezone name is a valid IANA zone.

        Args:
            value: The timezone name read from the configuration.

        Returns:
            The unchanged timezone name when it is valid.

        Raises:
            ValueError: If the name is not a known zoneinfo zone.
        """
        try:
            _ = ZoneInfo(value)
        except (KeyError, ValueError) as err:
            msg = f"'{value}' is not a valid IANA timezone name"
            raise ValueError(msg) from err
        return value

    @model_validator(mode="after")
    def _check_webhook_url(self) -> Self:
        """Require a non-blank webhook URL when webhooks are enabled.

        Returns:
            The validated configuration instance.

        Raises:
            ValueError: If webhooks are enabled and the URL is blank.
        """
        if self.use_webhooks and not self.webhook_url.strip():
            msg = "webhook-url must be set when use-webhooks is enabled"
            raise ValueError(msg)
        return self


class TelegramConfig(BaseModel):
    """Telegram bot configuration.

    Attributes:
        token: Telegram bot API token.
        admin_ids: Telegram user identifiers with admin privileges.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    token: str = Field(description="Telegram bot API token.")
    admin_ids: list[int] = Field(
        description="Telegram user identifiers with admin privileges.",
    )


class ApiConfig(BaseModel):
    """CRTM cloud API configuration.

    Attributes:
        metro_api_certificate: Path to the metro API client certificate.
        mbc_api_key: MBC API key.
        mbc_api_certificate: MBC API certificate.
        mbc_api_client_id: MBC API client identifier.
        mbc_api_gmp_id: MBC API GMP identifier.
        bicimad_api_key: BiciMAD API key.
        bicimad_api_client_id: BiciMAD API client identifier.
        request_timeout: Timeout in seconds for API requests.
        weather_lat: Latitude used for the weather forecast.
        weather_lng: Longitude used for the weather forecast.
        weather_lang: Language code of the weather forecast.
        weather_app_id: Application identifier of the weather API.
        mbc_request_delay_min: Minimum delay in seconds between MBC calls.
        mbc_request_delay_max: Maximum delay in seconds between MBC calls.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    metro_api_certificate: FilePath = Field(
        description="Path to the metro API client certificate.",
    )
    mbc_api_key: str = Field(description="MBC API key.")
    mbc_api_certificate: str = Field(description="MBC API certificate.")
    mbc_api_client_id: str = Field(description="MBC API client identifier.")
    mbc_api_gmp_id: str = Field(description="MBC API GMP identifier.")
    bicimad_api_key: str = Field(description="BiciMAD API key.")
    bicimad_api_client_id: str = Field(
        description="BiciMAD API client identifier.",
    )
    request_timeout: float = Field(
        default=15.0,
        gt=0,
        description="Timeout in seconds for API requests.",
    )
    weather_lat: float = Field(
        default=40.49,
        description="Latitude used for the weather forecast.",
    )
    weather_lng: float = Field(
        default=-3.68,
        description="Longitude used for the weather forecast.",
    )
    weather_lang: str = Field(
        default="es",
        description="Language code of the weather forecast.",
    )
    weather_app_id: str = Field(
        default="mad",
        description="Application identifier of the weather API.",
    )
    mbc_request_delay_min: float = Field(
        default=0.5,
        ge=0,
        description="Minimum delay in seconds between MBC calls.",
    )
    mbc_request_delay_max: float = Field(
        default=1.5,
        ge=0,
        description="Maximum delay in seconds between MBC calls.",
    )

    @model_validator(mode="after")
    def _check_delay_range(self) -> Self:
        """Ensure the minimum MBC delay does not exceed the maximum.

        Returns:
            The validated configuration instance.

        Raises:
            ValueError: If the minimum delay is greater than the maximum.
        """
        if self.mbc_request_delay_min > self.mbc_request_delay_max:
            msg = "mbc-request-delay-min must be <= mbc-request-delay-max"
            raise ValueError(msg)
        return self


class PathsConfig(BaseModel):
    """Filesystem locations of the bot data files.

    Derived file paths are read-only properties built from 'data_dir'.

    Attributes:
        data_dir: Directory holding the cached and generated data files.
        database: Optional override of the SQLite database file.
        bicimad_json: Cached BiciMAD stations data file.
        metro_json: Cached metro stations data file.
        cercanias_json: Cached cercanias stations data file.
        emt_json: Cached EMT stops data file.
        interurbanos_json: Cached interurban stops data file.
        suggestions_file: File storing user suggestions.
        reports_file: File storing user reports.
        plans_index_file: JSON index of downloaded plans and their state.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    data_dir: Path = Field(
        default=Path("data"),
        description="Directory holding the cached and generated data files.",
    )
    database: Path | None = Field(
        default=None,
        description=(
            "Optional SQLite database file override. Defaults to"
            " '<data-dir>/crtm.db' when unset."
        ),
    )

    @property
    def database_file(self) -> Path:
        """Return the SQLite database file in use.

        Returns:
            The 'database' override when set, otherwise 'crtm.db' inside
            'data_dir'.
        """
        if self.database is not None:
            return self.database
        return self.data_dir / "crtm.db"

    @property
    def mbc_refresh_token_file(self) -> Path:
        """Return the file storing the MBC refresh token.

        Returns:
            The path to 'mbc_refresh_token' inside 'data_dir'.
        """
        return self.data_dir / "mbc_refresh_token"

    @property
    def bicimad_session_token_file(self) -> Path:
        """Return the file storing the BiciMAD session token.

        Returns:
            The path to 'bicimad_session_token' inside 'data_dir'.
        """
        return self.data_dir / "bicimad_session_token"

    @property
    def bicimad_json(self) -> Path:
        """Return the cached BiciMAD stations data file.

        Returns:
            The path to 'bicimad.json' inside 'data_dir'.
        """
        return self.data_dir / "bicimad.json"

    @property
    def metro_json(self) -> Path:
        """Return the cached metro stations data file.

        Returns:
            The path to 'metro.json' inside 'data_dir'.
        """
        return self.data_dir / "metro.json"

    @property
    def cercanias_json(self) -> Path:
        """Return the cached cercanias stations data file.

        Returns:
            The path to 'cercanias.json' inside 'data_dir'.
        """
        return self.data_dir / "cercanias.json"

    @property
    def emt_json(self) -> Path:
        """Return the cached EMT stops data file.

        Returns:
            The path to 'emt.json' inside 'data_dir'.
        """
        return self.data_dir / "emt.json"

    @property
    def interurbanos_json(self) -> Path:
        """Return the cached interurban stops data file.

        Returns:
            The path to 'interurbanos.json' inside 'data_dir'.
        """
        return self.data_dir / "interurbanos.json"

    @property
    def suggestions_file(self) -> Path:
        """Return the file storing user suggestions.

        Returns:
            The path to 'suggestions.txt' inside 'data_dir'.
        """
        return self.data_dir / "suggestions.txt"

    @property
    def reports_file(self) -> Path:
        """Return the file storing user reports.

        Returns:
            The path to 'reports.txt' inside 'data_dir'.
        """
        return self.data_dir / "reports.txt"

    @property
    def plans_index_file(self) -> Path:
        """Return the JSON index of downloaded plans.

        Returns:
            The path to 'plans.json' inside 'data_dir'.
        """
        return self.data_dir / "plans.json"

    @property
    def plans_cache_dir(self) -> Path:
        """Return the directory holding cached plan files.

        Returns:
            The path to the 'plans' directory inside 'data_dir'.
        """
        return self.data_dir / "plans"


class PlanEntry(BaseModel):
    """A transport plan downloaded by the bot.

    Attributes:
        name: Human-readable plan name shown to users.
        url: Remote address the plan is downloaded from.
        user_agent: Optional User-Agent header sent with the download.
        kind: Optional file type; inferred from the URL when missing.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    name: str = Field(description="Human-readable plan name shown to users.")
    url: HttpUrl = Field(
        description="Remote address the plan is downloaded from.",
    )
    user_agent: str | None = Field(
        default=None,
        description="Optional User-Agent header sent with the download.",
    )
    kind: Literal["pdf", "image"] | None = Field(
        default=None,
        description=(
            "File type; if missing it is inferred from the URL "
            "(.pdf is pdf, anything else is image)."
        ),
    )


class PlansConfig(BaseModel):
    """Plans download settings.

    Attributes:
        ttl_days: Days before a plan is downloaded again.
        plans: Plans the bot downloads and caches.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    ttl_days: int = Field(
        default=30,
        ge=1,
        description="Days before a plan is downloaded again.",
    )
    plans: list[PlanEntry] = Field(
        default_factory=list[PlanEntry],
        description="Plans the bot downloads and caches.",
    )


class WebAppConfig(BaseModel):
    """Telegram Mini App settings.

    Attributes:
        url: Public HTTPS URL of the Mini App, ending in '/app/'. None
            disables the chat menu button.
        static_dir: Directory holding the compiled web app.
        init_data_max_age: Max age in seconds of Telegram initData.
        arrivals_ttl_seconds: Seconds a stop's arrivals are cached.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    url: str | None = Field(
        default=None,
        description=(
            "Public HTTPS URL of the Mini App, ending in '/app/'. Unset"
            " disables the chat menu button."
        ),
    )
    static_dir: Path = Field(
        default=Path("webapp/dist"),
        description="Directory holding the compiled web app.",
    )
    init_data_max_age: int = Field(
        default=86400,
        ge=1,
        description="Max age in seconds of Telegram initData (auth_date).",
    )
    arrivals_ttl_seconds: int = Field(
        default=20,
        ge=0,
        description="Seconds a stop's arrivals are cached.",
    )

    @field_validator("url")
    @classmethod
    def _check_url(cls, value: str | None) -> str | None:
        """Ensure the Mini App URL is HTTPS and ends with a slash.

        Args:
            value: The URL read from the configuration, or None.

        Returns:
            The unchanged URL when it is valid, or None when unset.

        Raises:
            ValueError: If the URL does not start with 'https://' or does
                not end with '/'.
        """
        if value is None:
            return value
        if not value.startswith("https://"):
            msg = "webapp-settings.url must start with 'https://'"
            raise ValueError(msg)
        if not value.endswith("/"):
            msg = "webapp-settings.url must end with '/'"
            raise ValueError(msg)
        return value


class AppConfig(BaseModel):
    """Complete application configuration.

    Sections are read from kebab-case TOML tables. The 'paths', 'plans'
    and 'webapp' sections are optional and fall back to their defaults.

    Attributes:
        bot: Bot settings, read from the 'bot-settings' TOML section.
        telegram: Telegram settings, read from 'telegram-settings'.
        api: CRTM API settings, read from 'api-settings'.
        paths: Data file locations, read from the optional
            'paths-settings' section.
        plans: Plan download settings, read from the optional
            'plans-settings' section.
        webapp: Mini App settings, read from the optional
            'webapp-settings' section.
    """

    model_config: ClassVar[ConfigDict] = _SECTION_CONFIG

    bot: BotConfig = Field(
        alias="bot-settings",
        description="Bot settings, read from the 'bot-settings' section.",
    )
    telegram: TelegramConfig = Field(
        alias="telegram-settings",
        description="Telegram settings, read from 'telegram-settings'.",
    )
    api: ApiConfig = Field(
        alias="api-settings",
        description="CRTM API settings, read from 'api-settings'.",
    )
    paths: PathsConfig = Field(
        alias="paths-settings",
        default_factory=PathsConfig,
        description="Data file locations, read from 'paths-settings'.",
    )
    plans: PlansConfig = Field(
        alias="plans-settings",
        default_factory=PlansConfig,
        description="Plan download settings, read from 'plans-settings'.",
    )
    webapp: WebAppConfig = Field(
        alias="webapp-settings",
        default_factory=WebAppConfig,
        description="Mini App settings, read from 'webapp-settings'.",
    )


@lru_cache
def load_config() -> AppConfig:
    """Load and validate the application configuration from TOML.

    Reads the file located at FILES.configuration and validates it
    against AppConfig.

    Returns:
        The validated, immutable application configuration.

    Raises:
        OSError: If the configuration file cannot be read.
        ValidationError: If the TOML content does not match AppConfig.
    """
    with FILES.configuration.open("rb") as f:
        raw = tomllib.load(f)

    return AppConfig.model_validate(raw)
