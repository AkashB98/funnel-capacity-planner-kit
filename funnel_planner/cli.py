"""CLI: `python -m funnel_planner demo` and `python -m funnel_planner check`."""
from __future__ import annotations

import argparse
import json
import sys

from .model import default_config, simulate
from .scenarios import run_scenarios
from .solver import binding_stage, solve_staffing


def cmd_demo(_args) -> int:
    config = default_config()
    result = simulate(config)
    binding = binding_stage(config)
    plan = solve_staffing(config, clear_days=10, result=result)

    print("Funnel Capacity Planner — demo (synthetic data)")
    print(
        f"Stages: acquisition -> onboarding -> screening -> activation | "
        f"{config.days} days | flat volume {config.volume.base:.0f}/day"
    )
    print("\nPer-stage totals:")
    for name, totals in result.stage_totals().items():
        stage = config.stage(name)
        print(
            f"  {name:<12} capacity/day={stage.capacity:>6.0f} "
            f"processed={totals['processed']:>8.1f} "
            f"final_backlog={totals['final_backlog']:>7.1f}"
        )
    print(f"\nTotal entered:   {result.total_entered:.1f}")
    print(f"Total activated: {result.total_activated:.1f}")
    print(f"Total backlog:   {result.total_backlog():.1f}")
    print(
        f"\nBinding stage: {binding['binding_stage']} "
        f"(entry-equivalent capacity {binding['entry_equivalent_capacity']:.1f}/day "
        f"vs volume {binding['average_daily_volume']:.1f}/day)"
    )
    print("\nStaffing solver — headcount to clear backlog in 10 days:")
    for name, row in plan["stages"].items():
        print(
            f"  {name:<12} current={row['current_headcount']} "
            f"needed={row['needed_headcount']} (+{row['additional_headcount']})"
        )
    print("\nWhat-if scenarios:")
    for row in run_scenarios(config):
        print(
            f"  {row['scenario']:<32} activated={row['total_activated']:>8.1f} "
            f"backlog={row['total_final_backlog']:>8.1f} "
            f"binding={row['binding_stage']}"
        )
    return 0


def cmd_check(_args) -> int:
    config = default_config()
    config.validate()
    result = simulate(config)
    assert result.total_activated <= result.total_entered
    assert all(v >= 0 for v in result.final_backlog().values())
    payload = {
        "ok": True,
        "total_activated": result.total_activated,
        "binding_stage": binding_stage(config)["binding_stage"],
    }
    print(json.dumps(payload, sort_keys=True))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="funnel_planner")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo").set_defaults(func=cmd_demo)
    sub.add_parser("check").set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
