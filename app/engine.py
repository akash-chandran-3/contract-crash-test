"""Deterministic loss engine (seller's side). No AI, no I/O.

Only losses are counted: a favourable price move never offsets a penalty.
"""
import math
import random
from dataclasses import asdict, dataclass
from typing import Any

from app.schema import Contract

RUNS = 5000
SEED = 42

# Assumptions used when the contract is silent. Silence is not free:
# the buyer can still claim damages or reject the cargo.
SILENT_LATE_PCT_PER_DAY = 1.0
SILENT_MOISTURE_MAX = 14.0
REJECTION_LOSS_PCT = 20.0  # distressed resale of a rejected cargo

# Assumed likelihood and size of each disruption (illustrative, not fitted to data).
DELAY_CHANCE, DELAY_DAYS = 0.35, (1, 45)
STRIKE_CHANCE, STRIKE_DAYS = 0.10, (5, 30)
PRICE_SHOCK_STDEV = 15.0
MOISTURE_MEAN, MOISTURE_STDEV = 13.0, 0.8


@dataclass(frozen=True)
class Scenario:
    delay_days: int = 0  # the seller's own delay
    price_shock_pct: float = 0.0  # market move after signing
    moisture: float = 0.0  # delivered moisture, %
    port_strike_days: int = 0  # extra delay caused by a strike


# One disruption at a time, so each clause can be seen in isolation.
STRESS_TESTS: dict[str, Scenario] = {
    "30-day delay": Scenario(delay_days=30),
    "Market price +30%": Scenario(price_shock_pct=30),
    "Moisture at 15.5%": Scenario(moisture=15.5),
    "20-day port strike": Scenario(port_strike_days=20),
}


def late_penalty(c: Contract, days: int) -> float:
    rate = c.late_penalty_pct_per_day
    pct = (SILENT_LATE_PCT_PER_DAY if rate is None else rate) * days
    if c.penalty_cap is not None:
        pct = min(pct, c.penalty_cap)
    return c.value * pct / 100


def quality_loss(c: Contract, moisture: float) -> float:
    spec = c.quality_spec
    excess = moisture - (spec.moisture_max if spec else SILENT_MOISTURE_MAX)
    if excess <= 0:
        return 0.0
    if spec is None or spec.discount_pct_per_point is None:
        return c.value * REJECTION_LOSS_PCT / 100
    return c.value * min(excess * spec.discount_pct_per_point, 100) / 100


def price_loss(c: Contract, shock_pct: float) -> float:
    """A fixed-price seller misses out when the market rises."""
    pct = max(shock_pct, 0.0)
    if c.price_adjustment_clause:
        pct = min(pct, c.price_adjustment_clause.threshold_pct)
    return c.value * pct / 100


def loss_by_clause(c: Contract, s: Scenario) -> dict[str, float]:
    own_delay = late_penalty(c, s.delay_days)
    # Force majeure is charged only the EXTRA penalty the strike adds, so the
    # clauses always sum to the total, even when the cap is hit.
    excused = "port_strike" in c.force_majeure_events
    strike = 0.0 if excused else late_penalty(c, s.delay_days + s.port_strike_days) - own_delay
    return {
        "late_penalty": own_delay,
        "force_majeure": strike,
        "quality_spec": quality_loss(c, s.moisture),
        "price_adjustment": price_loss(c, s.price_shock_pct),
    }


def random_scenarios(n: int = RUNS, seed: int = SEED) -> list[Scenario]:
    """Independent of the contract, so two versions face identical disruptions."""
    rng = random.Random(seed)
    return [
        Scenario(
            delay_days=rng.randint(*DELAY_DAYS) if rng.random() < DELAY_CHANCE else 0,
            price_shock_pct=max(rng.gauss(0, PRICE_SHOCK_STDEV), -100.0),
            moisture=max(rng.gauss(MOISTURE_MEAN, MOISTURE_STDEV), 0.0),
            port_strike_days=rng.randint(*STRIKE_DAYS) if rng.random() < STRIKE_CHANCE else 0,
        )
        for _ in range(n)
    ]


def evaluate(c: Contract, s: Scenario) -> dict[str, Any]:
    clauses = loss_by_clause(c, s)
    return {"scenario": asdict(s), "total_loss": sum(clauses.values()), "by_clause": clauses}


def simulate(c: Contract, n: int = RUNS, seed: int = SEED) -> dict[str, Any]:
    if n < 1:
        raise ValueError("n must be at least 1")
    runs = [evaluate(c, s) for s in random_scenarios(n, seed)]
    runs.sort(key=lambda r: r["total_loss"], reverse=True)
    return {
        "runs": n,
        "seed": seed,
        "mean": sum(r["total_loss"] for r in runs) / n,
        "p95": runs[n - math.ceil(0.95 * n)]["total_loss"],  # nearest-rank, sorted descending
        "worst": runs[:5],
        # Average per run, so these add up to the mean.
        "loss_by_clause": {
            k: sum(r["by_clause"][k] for r in runs) / n for k in runs[0]["by_clause"]
        },
        "stress_tests": {name: evaluate(c, s) for name, s in STRESS_TESTS.items()},
    }
