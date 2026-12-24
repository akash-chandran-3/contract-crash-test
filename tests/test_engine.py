from typing import Any

import pytest

from app.db import load_sample
from app.engine import Scenario, late_penalty, loss_by_clause, price_loss, quality_loss, simulate
from app.schema import Contract


def contract(**changes: Any) -> Contract:
    """Sample wheat contract (1000t x $250 = $250,000) with some clauses changed."""
    return Contract(**{**load_sample().model_dump(), **changes})


@pytest.mark.parametrize("cap, days, expected", [
    (None, 0, 0),
    (None, 30, 37_500),
    (5, 30, 12_500),
    (5, 10, 12_500),  # exactly at the cap
    (5, 9, 11_250),  # just below it
    (0, 30, 0),  # a 0% cap is not the same as no cap
])
def test_late_penalty(cap: float | None, days: int, expected: float) -> None:
    assert late_penalty(contract(penalty_cap=cap), days) == pytest.approx(expected)


def test_silent_late_clause_uses_assumed_damages() -> None:
    assert late_penalty(contract(late_penalty_pct_per_day=None), 10) == pytest.approx(25_000)


@pytest.mark.parametrize("spec, moisture, expected", [
    ({"moisture_max": 13.5, "discount_pct_per_point": 1.5}, 13.5, 0),
    ({"moisture_max": 13.5, "discount_pct_per_point": 1.5}, 15.5, 7_500),
    ({"moisture_max": 13.5}, 15.5, 50_000),  # no remedy: cargo rejected
    (None, 15.5, 50_000),
])
def test_quality(spec: dict[str, float] | None, moisture: float, expected: float) -> None:
    assert quality_loss(contract(quality_spec=spec), moisture) == pytest.approx(expected)


@pytest.mark.parametrize("clause, shock, expected", [
    (None, 30, 75_000),
    (None, -30, 0),
    ({"threshold_pct": 10}, 30, 25_000),
    ({"threshold_pct": 10}, 5, 12_500),
])
def test_price(clause: dict[str, float] | None, shock: float, expected: float) -> None:
    assert price_loss(contract(price_adjustment_clause=clause), shock) == pytest.approx(expected)


def test_strike_is_excused_only_if_listed() -> None:
    s = Scenario(delay_days=10, port_strike_days=20)
    exposed = loss_by_clause(contract(), s)
    assert (exposed["late_penalty"], exposed["force_majeure"]) == pytest.approx((12_500, 25_000))
    covered = loss_by_clause(contract(force_majeure_events=["port strike"]), s)
    assert (covered["late_penalty"], covered["force_majeure"]) == pytest.approx((12_500, 0))


def test_strike_adds_nothing_once_cap_is_hit() -> None:
    losses = loss_by_clause(contract(penalty_cap=5), Scenario(delay_days=10, port_strike_days=20))
    assert losses["late_penalty"] == pytest.approx(12_500)
    assert losses["force_majeure"] == pytest.approx(0)


def test_simulation_is_repeatable_and_consistent() -> None:
    r = simulate(contract())
    assert r == simulate(contract())
    assert r != simulate(contract(), seed=1)
    assert sum(r["loss_by_clause"].values()) == pytest.approx(r["mean"])
    totals = [w["total_loss"] for w in r["worst"]]
    assert len(totals) == 5 and totals == sorted(totals, reverse=True)
    assert r["mean"] < r["p95"] < totals[-1]


def test_adding_a_cap_reduces_loss() -> None:
    before, after = simulate(contract()), simulate(contract(penalty_cap=5))
    assert after["mean"] < before["mean"]
    assert after["p95"] < before["p95"]
