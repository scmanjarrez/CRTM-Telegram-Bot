"""Static fare table model and loader.

Pure domain model. Reads the versioned TOML file shipped with the
package. No network I/O.
"""

import tomllib
from datetime import date
from pathlib import Path
from typing import Final

from pydantic import BaseModel, Field, HttpUrl

DEFAULT_FARES_PATH: Final[Path] = (
    Path(__file__).parent.parent / "resources" / "fares.toml"
)
"""Default location of the bundled fares TOML file."""


class FareItem(BaseModel, frozen=True):
    """Single fare product with its price.

    Attributes:
        name: Product name.
        price: Free-text price, as published.
        note: Optional extra information about the product.
    """

    name: str = Field(description="Product name.")
    price: str = Field(description="Free-text price, as published.")
    note: str | None = Field(
        default=None,
        description="Optional extra information about the product.",
    )


class FareGroup(BaseModel, frozen=True):
    """Group of related fare products.

    Attributes:
        name: Group name.
        items: Fare products in the group.
    """

    name: str = Field(description="Group name.")
    items: tuple[FareItem, ...] = Field(
        description="Fare products in the group.",
    )


class FareTable(BaseModel, frozen=True, populate_by_name=True):
    """Versioned table of fares with validity date and official source.

    Attributes:
        valid_from: Date from which the fares apply.
        source: Official URL of the fares.
        groups: Ordered groups of fare products.
    """

    valid_from: date = Field(
        alias="valid-from",
        description="Date from which the fares apply.",
    )
    source: HttpUrl = Field(description="Official URL of the fares.")
    groups: tuple[FareGroup, ...] = Field(
        description="Ordered groups of fare products.",
    )


def load_fares(path: Path | None = None) -> FareTable:
    """Load and validate the fare table from a TOML file.

    Errors are not caught: a missing or invalid file fails fast.

    Args:
        path: TOML file to read. Defaults to the bundled fares file.

    Returns:
        The validated fare table.

    Raises:
        OSError: If the file cannot be opened.
        tomllib.TOMLDecodeError: If the file is not valid TOML.
        pydantic.ValidationError: If the content does not match the
            fare table schema.
    """
    target = path if path is not None else DEFAULT_FARES_PATH
    with target.open("rb") as file:
        data = tomllib.load(file)
    return FareTable.model_validate(data)
