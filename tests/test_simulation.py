import math
import unittest

from simulation import Vehicle, simulate


class Constant:
    def __init__(self, command):
        self.command = command

    def reset(self):
        self.calls = 0

    def compute(self, obs):
        self.calls += 1
        return self.command


class VehicleTests(unittest.TestCase):
    def test_step_response(self):
        car = Vehicle(velocity=10)
        for _ in range(10):
            car.step(2, 0.1)
        self.assertAlmostEqual(car.acceleration, 2 * (1 - math.exp(-2)))
        self.assertAlmostEqual(car.velocity, 11 + math.exp(-2))
        self.assertAlmostEqual(car.position, 10.5 - 0.5 * math.exp(-2))

    def test_brake_stop_and_restart(self):
        car = Vehicle(velocity=1, acceleration=-2)
        car.step(-2, 1)
        self.assertEqual((car.position, car.velocity, car.acceleration), (0.25, 0, 0))
        car.step(-5, 1)
        self.assertEqual(car.position, 0.25)
        car.step(2, 0.1)
        self.assertGreater(car.velocity, 0)

    def test_residual_braking(self):
        car = Vehicle(velocity=0.01, acceleration=-3)
        car.step(2, 1)
        self.assertGreater(car.position, 0)
        self.assertGreater(car.velocity, 0)


class LoopTests(unittest.TestCase):
    def test_equilibrium_and_reset(self):
        controller = Constant(0)
        for _ in range(2):
            result = simulate(controller, [20] * 601, initial_distance=35)
            self.assertEqual(result.status, "completed")
            self.assertEqual(controller.calls, 600)
            self.assertEqual(len(result.rows), 601)
            self.assertIsNone(result.rows[-1]["control_input"])
            self.assertTrue(all(row["error"] == 0 for row in result.rows))

    def test_observation_and_limit(self):
        car = Vehicle(velocity=20, acceleration=1)
        result = simulate(Constant(-6), [18, 19], vehicle=car)
        first, last = result.rows
        self.assertEqual(first["error"], 10)
        self.assertEqual(first["error_rate"], -3.5)
        self.assertEqual(first["control_input"], -6)
        self.assertEqual(first["applied_input"], -5)
        self.assertAlmostEqual(last["lead_position"], 46.85)
        self.assertEqual(car.position, 0)

    def test_collision_between_samples(self):
        # d(t) = 0.0016 - 0.1t + t²，两个采样点车距均为正。
        result = simulate(Constant(-2), [10, 10], initial_distance=0.0016,
                          vehicle=Vehicle(velocity=10.1, acceleration=-2))
        self.assertEqual(result.status, "collision")
        self.assertAlmostEqual(result.rows[-1]["time"], 0.02)
        self.assertEqual(result.rows[-1]["distance"], 0)

    def test_collision_before_stop(self):
        result = simulate(Constant(-2), [0, 0], initial_distance=0.16,
                          vehicle=Vehicle(velocity=1, acceleration=-2), dt=1)
        self.assertEqual(result.status, "collision")
        self.assertAlmostEqual(result.rows[-1]["time"], 0.2)

    def test_controller_failure(self):
        for command in (math.nan, math.inf, None):
            result = simulate(Constant(command), [10, 10])
            self.assertEqual(result.status, "controller_error")
            self.assertTrue(result.reason)
            self.assertEqual(len(result.rows), 1)
