import unittest

from funnel_planner.model import FunnelConfig, Stage, VolumeProfile, default_config
from funnel_planner.solver import (
    binding_stage,
    entry_equivalent_capacities,
    solve_staffing,
)


class TestBindingStage(unittest.TestCase):
    def test_default_config_binding_is_screening(self):
        # Entry-equivalent: acq 240, onb 160/0.6=266.7,
        # screening 48/(0.6*0.5)=160, activation 100/(0.6*0.5*0.8)=416.7
        result = binding_stage(default_config())
        equiv = entry_equivalent_capacities(default_config())
        self.assertEqual(result["binding_stage"], "screening")
        self.assertEqual(equiv["acquisition"], 240.0)
        self.assertEqual(equiv["screening"], 160.0)
        self.assertTrue(result["volume_exceeds_capacity"])

    def test_tight_screening_is_binding(self):
        config = FunnelConfig(
            stages=(
                Stage("acquisition", 10, 100.0, 0.60),
                Stage("onboarding", 10, 100.0, 0.50),
                Stage("screening", 1, 10.0, 0.80),
                Stage("activation", 10, 100.0, 1.0),
            ),
            volume=VolumeProfile("flat", 100.0),
            days=5,
        )
        self.assertEqual(binding_stage(config)["binding_stage"], "screening")
        self.assertTrue(binding_stage(config)["volume_exceeds_capacity"])


class TestSolver(unittest.TestCase):
    def test_solver_never_recommends_fewer_than_needed_for_inflow(self):
        plan = solve_staffing(default_config(), clear_days=10)
        for row in plan["stages"].values():
            self.assertGreaterEqual(row["needed_headcount"], 1)
            self.assertEqual(
                row["additional_headcount"],
                max(0, row["needed_headcount"] - row["current_headcount"]),
            )

    def test_shorter_clear_window_needs_at_least_as_many_people(self):
        fast = solve_staffing(default_config(), clear_days=3)
        slow = solve_staffing(default_config(), clear_days=20)
        for name in fast["stages"]:
            self.assertGreaterEqual(
                fast["stages"][name]["needed_headcount"],
                slow["stages"][name]["needed_headcount"],
            )

    def test_invalid_clear_days_rejected(self):
        with self.assertRaises(ValueError):
            solve_staffing(default_config(), clear_days=0)


if __name__ == "__main__":
    unittest.main()
