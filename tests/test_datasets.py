import math
import unittest
from collections import Counter

from simulation.datasets import development_set, test_matrix as fixed_cases


class DatasetTests(unittest.TestCase):
    def test_matrix_and_roles(self):
        cases = fixed_cases()
        self.assertEqual(Counter(c.family for c in cases), {"S1": 10, "S2": 12, "S3": 12})
        self.assertEqual(len({c.scenario_id for c in cases}), 34)
        self.assertEqual(len({tuple(c.lead_speeds()) for c in cases}), 25)
        self.assertEqual(Counter(c.role for c in cases), {"test": 32, "balance": 1, "seen": 1})
        self.assertEqual(cases[3].role, "seen")
        self.assertEqual(cases[3].initial_distance, 45)
        self.assertEqual([c.ego_velocity for c in cases[5:9]], [25, 23, 17, 15])
        for case in cases[5:10]:
            self.assertEqual(case.initial_distance, 5 + 1.5 * case.ego_velocity)

    def test_ramp_and_period(self):
        for case in fixed_cases():
            speeds = case.lead_speeds()
            if case.family == "S2":
                self.assertEqual(speeds[:101], [20] * 101)
                self.assertAlmostEqual(speeds[110], 20 + case.acceleration)
                self.assertAlmostEqual(speeds[-1], 20 + case.speed_change)
            if case.family == "S3":
                start, end = case.evaluation_window
                self.assertAlmostEqual(start * case.omega, math.tau)
                self.assertEqual(end, 4 * start)
                self.assertLess((len(speeds) - 2) / 10, end)
                self.assertGreaterEqual((len(speeds) - 1) / 10, end)
                self.assertAlmostEqual(speeds[10], 20 + case.amplitude * math.sin(case.omega))

    def test_reproducible_and_disjoint(self):
        dev = development_set(100, seed=42)
        self.assertEqual(dev[:20], development_set())
        self.assertNotEqual(dev[0].initial_distance, development_set(seed=43)[0].initial_distance)
        combined = fixed_cases() + dev
        keys = {(c.ego_velocity, c.initial_distance, tuple(c.lead_speeds())) for c in combined}
        self.assertEqual(len(keys), len(combined))
        with self.assertRaises(ValueError):
            development_set(0)
