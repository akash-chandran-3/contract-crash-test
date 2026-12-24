"""Find missing clauses and price each one by comparing with a typical fix."""
from typing import Any

from app.engine import RUNS, SEED, SILENT_MOISTURE_MAX, loss_by_clause, random_scenarios
from app.schema import Contract

# (id, title, what goes wrong, suggested change); change values are illustrative benchmarks.
Gap = tuple[str, str, str, dict[str, Any]]


def missing_clauses(c: Contract) -> list[Gap]:
    gaps: list[Gap] = []
    if c.late_penalty_pct_per_day is None:
        gaps.append(("late_penalty", "No late delivery clause",
                     "Delivery is late and the buyer claims open-ended damages",
                     {"late_penalty_pct_per_day": 0.5}))
    if c.penalty_cap is None:
        gaps.append(("penalty_cap", "No cap on late penalties",
                     "A long delay keeps adding penalties without limit",
                     {"penalty_cap": 5.0}))
    if "port_strike" not in c.force_majeure_events:
        gaps.append(("port_strike", "Port strikes are not force majeure",
                     "A strike delays the cargo and the seller still pays",
                     {"force_majeure_events": [*c.force_majeure_events, "port_strike"]}))
    if c.quality_spec is None or c.quality_spec.discount_pct_per_point is None:
        limit = c.quality_spec.moisture_max if c.quality_spec else SILENT_MOISTURE_MAX
        gaps.append(("quality_remedy", "No remedy for wet cargo",
                     "Moisture is too high and the buyer rejects the whole cargo",
                     {"quality_spec": {"moisture_max": limit, "discount_pct_per_point": 1.5}}))
    if c.price_adjustment_clause is None:
        gaps.append(("price_adjustment", "No price adjustment clause",
                     "The market price jumps but the seller is locked in",
                     {"price_adjustment_clause": {"threshold_pct": 10.0}}))
    return gaps


def find_gaps(c: Contract, n: int = RUNS, seed: int = SEED) -> list[dict[str, Any]]:
    """Exposure = loss now minus loss with the fix, over the same scenarios.

    Fixes overlap (a cap also limits strike penalties), so exposures must not be added up.
    """
    scenarios = random_scenarios(n, seed)

    def totals(contract: Contract) -> list[float]:
        return [sum(loss_by_clause(contract, s).values()) for s in scenarios]

    now = totals(c)
    found = []
    for gap_id, title, scenario, fix in missing_clauses(c):
        fixed = totals(Contract(**{**c.model_dump(), **fix}))
        saved = [a - b for a, b in zip(now, fixed)]
        if max(saved) <= 0:  # e.g. no cap is needed when the penalty rate is 0
            continue
        found.append({
            "id": gap_id, "title": title, "scenario": scenario, "suggested_fix": fix,
            "avg_exposure": sum(saved) / n, "max_exposure": max(saved),
        })
    return sorted(found, key=lambda g: g["avg_exposure"], reverse=True)
