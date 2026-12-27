"""S1 联调示例。增益仅用于演示。"""
from . import Observation, simulate


class ExamplePD:
    def reset(self):
        pass

    def compute(self, obs: Observation) -> float:
        return 0.3 * obs.error + 0.6 * obs.error_rate


if __name__ == "__main__":
    result = simulate(ExamplePD(), [20.0] * 601, initial_distance=45.0)
    result.to_csv("outputs/s1_demo.csv")
    print(result.status, result.reason, len(result.rows), "rows")
    print(f"Final gap: {result.rows[-1]['distance']:.6f} m")
