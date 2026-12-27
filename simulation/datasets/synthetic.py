"""自建工况。速度单位 m/s，距离 m，时间 s，角频率 rad/s。"""
from dataclasses import dataclass
from math import ceil, sin, tau
from random import Random

from .. import Controller, SimulationResult, Vehicle, simulate


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    role: str
    family: str
    initial_distance: float = 35.0
    ego_velocity: float = 20.0
    speed_change: float = 0.0
    acceleration: float = 0.0
    amplitude: float = 0.0
    omega: float = 0.0

    @property
    def evaluation_window(self) -> tuple[float, float]:
        if self.family == "S3":
            period = tau / self.omega
            return period, 4 * period
        return 0.0, 60.0

    def lead_speeds(self) -> list[float]:
        """每 0.1 s 一个样本，包含起点，末样本覆盖评价终点。"""
        if self.family == "S1":
            return [20.0] * 601
        if self.family == "S2":
            ramp_duration = self.speed_change / self.acceleration
            return [
                20.0 + self.acceleration * min(max(k / 10 - 10.0, 0.0), ramp_duration)
                for k in range(601)
            ]
        if self.family == "S3":
            steps = ceil(self.evaluation_window[1] * 10)
            return [
                20.0 + self.amplitude * sin(self.omega * k / 10)
                for k in range(steps + 1)
            ]
        raise ValueError(f"未知工况 {self.family}")

    def run(self, controller: Controller, *, vehicle_tau=0.5) -> SimulationResult:
        return simulate(
            controller, self.lead_speeds(), dt=0.1,
            initial_distance=self.initial_distance,
            vehicle=Vehicle(velocity=self.ego_velocity, tau=vehicle_tau),
        )


def _constant_speed(case_id, role, *, error=0.0, relative_velocity=0.0):
    velocity = 20.0 - relative_velocity
    gap = 5.0 + 1.5 * velocity + error
    return Scenario(case_id, role, "S1", initial_distance=gap, ego_velocity=velocity)


def test_matrix() -> list[Scenario]:
    """固定编号与顺序。已见场景和平衡校验保留单独的用途标签。"""
    cases = []
    for index, error in enumerate((-10, -5, 5, 10, 20), start=1):
        role = "seen" if error == 10 else "test"
        cases.append(_constant_speed(f"S1-{index:02}", role, error=error))
    for index, relative in enumerate((-5, -3, 3, 5), start=6):
        cases.append(_constant_speed(f"S1-{index:02}", "test", relative_velocity=relative))
    cases.append(Scenario("S1-10", "balance", "S1"))

    index = 1
    for change in (5, 10, -5, -10):
        rates = (0.5, 1, 2) if change > 0 else (-0.5, -1.5, -3)
        for rate in rates:
            cases.append(Scenario(f"S2-{index:02}", "test", "S2",
                                  speed_change=change, acceleration=rate))
            index += 1

    index = 1
    for amplitude in (1, 3, 5):
        for omega in (0.1, 0.2, 0.4, 0.6):
            cases.append(Scenario(f"S3-{index:02}", "test", "S3",
                                  amplitude=amplitude, omega=omega))
            index += 1
    return cases


def _sample(rng, seed, index):
    case_id = f"dev-{seed}-{index + 1:04}"
    group, family = divmod(index, 3)
    sign = -1 if group % 2 == 0 else 1
    if family == 0:
        if group % 4 < 2:
            limit = 10 if sign < 0 else 20
            return _constant_speed(case_id, "dev", error=sign * rng.uniform(5, limit))
        return _constant_speed(case_id, "dev", relative_velocity=sign * rng.uniform(2, 5))
    if family == 1:
        limit = 3 if sign < 0 else 2
        return Scenario(case_id, "dev", "S2", speed_change=sign * rng.uniform(5, 10),
                        acceleration=sign * rng.uniform(0.5, limit))
    return Scenario(case_id, "dev", "S3", amplitude=rng.uniform(1, 5),
                    omega=rng.uniform(0.1, 0.6))


def development_set(count: int = 20, seed: int = 42) -> list[Scenario]:
    """轮换工况，分别抽样。相同种子下增加数量时保留已生成的前缀。"""
    if type(count) is not int or count <= 0:
        raise ValueError("场景数量必须为正整数")
    if type(seed) is not int:
        raise ValueError("随机种子必须为整数")
    rng = Random(seed)
    cases = []
    # 禁止完整参数重复。S1 各组刻意共享同一条匀速轨迹。
    used = {case_parameters(case) for case in test_matrix()}
    while len(cases) < count:
        case = _sample(rng, seed, len(cases))
        key = case_parameters(case)
        if key not in used:
            used.add(key)
            cases.append(case)
    return cases


def case_parameters(case):
    return (case.initial_distance, case.ego_velocity, case.speed_change,
            case.acceleration, case.amplitude, case.omega)
