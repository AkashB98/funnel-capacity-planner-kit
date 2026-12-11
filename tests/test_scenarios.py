import unittest

from funnel_planner.model import default_config
from funnel_planner.scenarios import run_scenarios


class TestScenarios(unittest.TestCase):
    def setUp(self):
        self.rows = {r["scenario"]: r for r in run_scenarios(default_config())}

    def test_three_scenarios_present(self):
        self.assertEqual(
            set(self.rows),
            {"baseline", "volume_spike_1.5x_mid_period", "screener_throughput_down_30pct"},
        )

    def test_volume_spike_enters_more_and_backlogs_at_least_as_much(self):
        base, spike = self.rows["baseline"], self.rows["volume_spike_1.5x_mid_period"]
        self.assertGreater(spike["total_entered"], base["total_entered"])
        self.assertGreaterEqual(
            spike["total_final_backlog"], base["total_final_backlog"]
        )

    def test_slower_screeners_reduce_activations(self):
        base = self.rows["baseline"]
        slow = self.rows["screener_throughput_down_30pct"]
        self.assertLessEqual(slow["total_activated"], base["total_activated"])
        self.assertGreaterEqual(
            slow["final_backlog_by_stage"]["screening"],
            base["final_backlog_by_stage"]["screening"],
        )


if __name__ == "__main__":
    unittest.main()
