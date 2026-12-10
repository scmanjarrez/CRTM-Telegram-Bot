"""Bus route models with variants and ordered stop sequences.

Pure domain models. No I/O.
"""

from pydantic import BaseModel, Field


class BusVariant(BaseModel, frozen=True):
    """One variant of a bus route, identified by direction and headsign.

    Attributes:
        direction: Travel direction as provided by the API.
        headsign: Destination text displayed for this variant.
        stop_ids: Public stop codes in travel order.
    """

    direction: int = Field(description="Travel direction ('d') of the route.")
    headsign: str = Field(description="Headsign ('h') of the variant.")
    stop_ids: tuple[int, ...] = Field(
        description="Public stop codes in travel order.",
    )


class BusRoute(BaseModel, frozen=True):
    """A bus line with its deduplicated variants.

    Attributes:
        route_id: API route identifier, used as internal key.
        code: Public line code, for example '27' or '001'.
        name: Human-readable line name.
        variants: Deduplicated variants by direction and headsign.
    """

    route_id: str = Field(description="API route identifier, internal key.")
    code: str = Field(description="Public line code, for example '27'.")
    name: str = Field(description="Human-readable line name.")
    variants: tuple[BusVariant, ...] = Field(
        description="Deduplicated variants by direction and headsign.",
    )
