"""Binding-stage detection and a staffing solver.

Binding stage: translate every stage's capacity back into units of
*entry* volume. To serve one item entering acquisition, stage i must
handle prod(conversions of all stages before i) items. So stage i's
entry-equivalent capacity is capacity_i / prod(prior conversions).
The stage with the smallest entry-equivalent capacity limits the
whole funnel — no matter how much capacity the other stages add.
"""
from __future__ import annotations

import math

from .model import FunnelConfig, SimulationResult, simulate


def prior_conversion_product(config: FunnelConfig, stage_name: str) -> float:
    product = 1.0
    for stage in config.stages:
        if stage.name == stage_name:
            return product
        product *= stage.conversion_to_next
    raise KeyError(stage_name)


def entry_equivalent_capacities(config: FunnelConfig) -> dict[str, float]:
    return {
        s.name: round(s.capacity / prior_conversion_product(config, s.name), 6)
        for s in config.stages
    }


def binding_stage(config: FunnelConfig) -> dict:
    """Return the binding stage and how it compares to incoming volume."""
    equiv = entry_equivalent_capacities(config)
    name = min(equiv, key=lambda k: equiv[k])
    avg_volume = config.volume.average_daily(config.days)
    return {
        "binding_stage": name,
        "entry_equivalent_capacity": equiv[name],
        "average_daily_volume": round(avg_volume, 6),
        "entry_equivalent_capacities": equiv,
        "volume_exceeds_capacity": avg_volume > equiv[name],
        "headroom_ratio": round(equiv[name] / avg_volume, 6) if avg_volume else None,
    }


def solve_staffing(
    config: FunnelConfig, clear_days: int, result: SimulationResult | None = None
) -> dict:
    """Headcount per stage needed to clear the current backlog in N days
    while also handling the ongoing expected inflow over those N days.

    Expected daily input to stage i = average daily entry volume *
    prod(conversions before i). Total work = backlog_i + clear_days *
    expected input. Needed headcount = ceil(total / clear_days /
    throughput_per_person). This is a planning estimate, not a promise:
    it assumes the fixed conversion rates and the volume profile hold.
    """
    if clear_days < 1:
        raise ValueError("clear_days must be >= 1")
    if result is None:
        result = simulate(config)
    backlog = result.final_backlog()
    avg_volume = config.volume.average_daily(config.days)
    plan: dict[str, dict] = {}
    for stage in config.stages:
        expected_input = avg_volume * prior_conversion_product(config, stage.name)
        total_work = backlog[stage.name] + clear_days * expected_input
        needed_daily = total_work / clear_days
        needed = int(math.ceil(needed_daily / stage.throughput_per_person))
        plan[stage.name] = {
            "current_headcount": stage.headcount,
            "needed_headcount": needed,
            "additional_headcount": max(0, needed - stage.headcount),
            "backlog": backlog[stage.name],
            "expected_daily_input": round(expected_input, 6),
        }
    return {"clear_days": clear_days, "stages": plan}
