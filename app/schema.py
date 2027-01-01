"""Structured form of a commodity contract.

Losses are always measured from the SELLER's side.
An optional clause set to None (or an empty list) means "the contract is silent",
which is what the gap detector looks for.
"""
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Wording such as "strikes at ports" or "strikes or lockouts" covers port strikes, the
# event the engine simulates. Narrower wording ("strikes by seller's staff") does not.
STRIKE_WORDS = {"strike", "strikes"}
STRIKE_FILLER = {"port", "ports", "at", "in", "the", "any", "and", "or", "general",
                 "labour", "labor", "lockout", "lockouts"}


def is_port_strike(slug: str) -> bool:
    words = set(slug.split("_"))
    return bool(words & STRIKE_WORDS) and words <= STRIKE_WORDS | STRIKE_FILLER


class Strict(BaseModel):
    # Reject unknown keys and NaN/inf so bad AI output fails loudly.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class QualitySpec(Strict):
    moisture_max: float = Field(gt=0, le=100, description="Max moisture, %")
    discount_pct_per_point: float | None = Field(
        None, ge=0, le=100,
        description="Remedy: price discount (%) per moisture point over the max",
    )


class PriceAdjustment(Strict):
    threshold_pct: float = Field(
        ge=0, description="Price is adjusted for market moves beyond this %"
    )


class Contract(Strict):
    commodity: str = Field(min_length=1)
    quantity: float = Field(gt=0, description="Tonnes")
    price: float = Field(gt=0, description="USD per tonne")
    delivery_deadline: date
    late_penalty_pct_per_day: float | None = Field(
        None, ge=0, le=100, description="% of contract value per day late"
    )
    penalty_cap: float | None = Field(
        None, ge=0, le=100, description="Max total late penalty, % of contract value"
    )
    quality_spec: QualitySpec | None = None
    price_adjustment_clause: PriceAdjustment | None = None
    force_majeure_events: list[str] = Field(default_factory=list)

    @field_validator("force_majeure_events")
    @classmethod
    def normalise_events(cls, events: list[str]) -> list[str]:
        """'Port Strike' and 'port-strike' both become 'port_strike'."""
        slugs = ("_".join(e.lower().replace("-", " ").split()) for e in events)
        return list(dict.fromkeys(
            "port_strike" if is_port_strike(s) else s for s in slugs if s
        ))

    @property
    def value(self) -> float:
        return self.quantity * self.price
