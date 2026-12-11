"""What-if scenarios: same fixed conversion rates, changed levers only."""
from __future__ import annotations

from .model import FunnelConfig, VolumeProfile, simulate
from .solver import binding_stage


def _summarize(name: str, config: FunnelConfig) -> dict:
    result = simulate(config)
    return {
        "scenario": name,
        "total_entered": result.total_entered,
        "total_activated": result.total_activated,
        "total_final_backlog": result.total_backlog(),
        "final_backlog_by_stage": result.final_backlog(),
        "binding_stage": binding_stage(config)["binding_stage"],
    }


def run_scenarios(config: FunnelConfig) -> list[dict]:
    """Baseline plus two what-ifs (three levers a Growth S&O team owns)."""
    baseline = _summarize("baseline", config)

    spike_volume = VolumeProfile(
        kind="step",
        base=config.volume.base,
        step_day=max(2, config.days // 2),
        step_value=round(config.volume.base * 1.5, 6),
    )
    spike = _summarize("volume_spike_1.5x_mid_period", config.with_volume(spike_volume))

    screener = config.stage("screening")
    slower = config.with_stage(
        "screening",
        throughput_per_person=round(screener.throughput_per_person * 0.7, 6),
    )
    slower_summary = _summarize("screener_throughput_down_30pct", slower)

    return [baseline, spike, slower_summary]
