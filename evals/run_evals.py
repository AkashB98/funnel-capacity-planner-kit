"""Golden evals for the funnel capacity planner.

Compares simulation / binding / solver / scenario outputs against the
fixed expectations in golden.json and writes eval_report.json.
The report contains no timestamps and is serialized with sorted keys,
so it is byte-stable across repeated runs on the same code.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from funnel_planner.model import FunnelConfig, Stage, VolumeProfile, default_config, simulate
from funnel_planner.scenarios import run_scenarios
from funnel_planner.solver import binding_stage, solve_staffing

HERE = Path(__file__).resolve().parent


def roomy_config():
    return FunnelConfig(
        stages=(
            Stage("acquisition", 100, 100.0, 0.60),
            Stage("onboarding", 100, 100.0, 0.50),
            Stage("screening", 100, 100.0, 0.80),
            Stage("activation", 100, 100.0, 1.0),
        ),
        volume=VolumeProfile("flat", 100.0),
        days=10,
    )


def actual_results() -> dict:
    default = default_config()
    default_result = simulate(default)
    default_plan = solve_staffing(default, clear_days=10, result=default_result)
    scenarios = {r["scenario"]: r for r in run_scenarios(default)}
    return {
        "roomy_total_activated": simulate(roomy_config()).total_activated,
        "default_total_entered": default_result.total_entered,
        "default_total_activated": default_result.total_activated,
        "default_final_backlog": default_result.final_backlog(),
        "default_binding_stage": binding_stage(default)["binding_stage"],
        "default_solver_screening_needed": default_plan["stages"]["screening"][
            "needed_headcount"
        ],
        "default_solver_screening_additional": default_plan["stages"]["screening"][
            "additional_headcount"
        ],
        "spike_total_entered": scenarios["volume_spike_1.5x_mid_period"]["total_entered"],
        "slow_screener_activated": scenarios["screener_throughput_down_30pct"][
            "total_activated"
        ],
        "slow_screener_screening_backlog": scenarios["screener_throughput_down_30pct"][
            "final_backlog_by_stage"
        ]["screening"],
    }


def main() -> int:
    golden = json.loads((HERE / "golden.json").read_text(encoding="utf-8"))
    actual = actual_results()
    cases = []
    for name in sorted(golden):
        passed = actual.get(name) == golden[name]
        cases.append(
            {"case": name, "expected": golden[name], "actual": actual.get(name), "pass": passed}
        )
    report = {
        "all_pass": all(c["pass"] for c in cases),
        "cases": cases,
        "passed": sum(1 for c in cases if c["pass"]),
        "total": len(cases),
    }
    out = json.dumps(report, indent=2, sort_keys=True) + "\n"
    (HERE / "eval_report.json").write_text(out, encoding="utf-8")
    print(out, end="")
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
