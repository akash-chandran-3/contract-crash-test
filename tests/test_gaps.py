import pytest

from app.db import load_sample
from app.engine import simulate
from app.gaps import find_gaps
from app.schema import Contract


def test_sample_gaps_match_a_real_rerun() -> None:
    c = load_sample()
    gaps = find_gaps(c)
    assert {g["id"] for g in gaps} == {"penalty_cap", "port_strike", "price_adjustment"}
    for g in gaps:
        fixed = Contract(**{**c.model_dump(), **g["suggested_fix"]})
        assert g["avg_exposure"] == pytest.approx(simulate(c)["mean"] - simulate(fixed)["mean"])
        assert g["max_exposure"] >= g["avg_exposure"] > 0


def test_silent_contract_has_every_gap() -> None:
    c = Contract(commodity="Corn", quantity=1, price=1, delivery_deadline="2027-01-01")
    assert len(find_gaps(c)) == 5


@pytest.mark.parametrize("event, covered", [
    ("strikes_at_ports", True), ("Strikes or lockouts", True), ("port strike", True),
    ("strikes by seller's staff", False), ("air strikes", False), ("port closure", False),
])
def test_strike_wording(event: str, covered: bool) -> None:
    c = Contract(**{**load_sample().model_dump(), "force_majeure_events": [event]})
    assert ("port_strike" in c.force_majeure_events) is covered


def test_full_contract_has_none() -> None:
    c = Contract(**{
        **load_sample().model_dump(), "penalty_cap": 5,
        "force_majeure_events": ["Strikes"], "price_adjustment_clause": {"threshold_pct": 10},
    })
    assert find_gaps(c) == []
