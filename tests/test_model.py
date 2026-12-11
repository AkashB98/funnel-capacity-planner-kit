import unittest

from funnel_planner.model import (
    FunnelConfig,
    Stage,
    VolumeProfile,
    default_config,
    simulate,
)


def roomy_config(days=10, volume=100.0):
    return FunnelConfig(
        stages=(
            Stage("acquisition", 100, 100.0, 0.60),
            Stage("onboarding", 100, 100.0, 0.50),
            Stage("screening", 100, 100.0, 0.80),
            Stage("activation", 100, 100.0, 1.0),
        ),
        volume=VolumeProfile("flat", volume),
        days=days,
    )


class TestSimulation(unittest.TestCase):
    def test_no_bottleneck_activations_follow_fixed_conversions(self):
        # 100/day * 0.60 * 0.50 * 0.80 = 24 activated/day, 10 days = 240.
        result = simulate(roomy_config())
        self.assertEqual(result.total_activated, 240.0)
        self.assertEqual(result.total_backlog(), 0.0)
        self.assertEqual(result.total_entered, 1000.0)

    def test_backlog_accumulates_when_capacity_below_input(self):
        config = roomy_config(days=5).with_stage(
            "screening", headcount=1, throughput_per_person=10.0
        )
        # Screening receives 30/day, clears 10/day -> backlog grows 20/day.
        result = simulate(config)
        self.assertEqual(result.final_backlog()["screening"], 100.0)

    def test_step_profile_volume(self):
        profile = VolumeProfile("step", base=100.0, step_day=3, step_value=200.0)
        self.assertEqual(profile.volume_on(2), 100.0)
        self.assertEqual(profile.volume_on(3), 200.0)

    def test_backlog_carries_across_days(self):
        config = default_config()
        result = simulate(config)
        for rows in result.days[1:]:
            for prev, cur in zip(result.days[result.days.index(rows) - 1], rows):
                self.assertEqual(cur.backlog_start, prev.backlog_end)

    def test_invalid_stage_order_rejected(self):
        bad = FunnelConfig(
            stages=(
                Stage("onboarding", 1, 10.0, 0.5),
                Stage("acquisition", 1, 10.0, 0.6),
                Stage("screening", 1, 10.0, 0.8),
                Stage("activation", 1, 10.0, 1.0),
            ),
            volume=VolumeProfile("flat", 10.0),
            days=3,
        )
        with self.assertRaises(ValueError):
            simulate(bad)

    def test_deterministic_repeat_runs(self):
        a = simulate(default_config()).stage_totals()
        b = simulate(default_config()).stage_totals()
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
