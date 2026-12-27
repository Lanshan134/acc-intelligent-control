"""前车速度按控制周期采样，样本之间做线性插值。"""
import csv
from copy import copy
from dataclasses import asdict, dataclass
from math import isfinite, log
from pathlib import Path
from time import perf_counter
from typing import Protocol, Sequence

from .vehicle import Vehicle, first_nonpositive


@dataclass(frozen=True)
class Observation:
    distance: float
    desired_distance: float
    error: float
    error_rate: float
    relative_velocity: float
    ego_velocity: float
    ego_acceleration: float
    dt: float


class Controller(Protocol):
    def reset(self) -> None: ...
    def compute(self, obs: Observation) -> float: ...


@dataclass
class SimulationResult:
    rows: list[dict]
    status: str = "completed"
    reason: str = ""

    def to_csv(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(self.rows)


def _collision_time(ego, u, gap, speed, lead_acc, dt):
    # 前车不倒退。即使自车全程以最大加速度行驶也追不上时跳过求根。
    upper_acc = max(ego.acceleration, u, 0.0)
    if gap > ego.velocity * dt + 0.5 * upper_acc * dt**2:
        return None

    def state(t):
        car = copy(ego)
        if t > 0:
            car.step(u, t)
        return car

    def distance(t):
        return gap + speed * t + 0.5 * lead_acc * t**2 - (state(t).position - ego.position)

    def relative_speed(t):
        return speed + lead_acc * t - state(t).velocity

    # 停车前后分段。每段内自车加速度单调，相对速度至多有一个极值。
    stop = ego._stop_time(u, dt)
    cuts = [0.0, dt]
    if stop is not None and 0 < stop < dt:
        cuts.insert(1, stop)
    for start, end in zip(cuts, cuts[1:]):
        if stop is not None and start >= stop and u <= 0:
            break
        initial_acc = ego.acceleration if stop is None or start < stop else 0.0
        points = [start, end]
        if min(initial_acc, u) < lead_acc < max(initial_acc, u):
            peak = start + ego.tau * log((initial_acc - u) / (lead_acc - u))
            if start < peak < end:
                points.insert(1, peak)
        for left, right in zip(points, points[1:]):
            # 先检查车距局部最小值，避免漏掉周期内相撞后又分离的情况。
            if relative_speed(left) < 0 < relative_speed(right):
                minimum = first_nonpositive(lambda t: -relative_speed(t), left, right)
                if distance(minimum) <= 0:
                    return first_nonpositive(distance, left, minimum)
            if distance(right) <= 0:
                return first_nonpositive(distance, left, right)
    return None


def simulate(
    controller: Controller,
    lead_speeds: Sequence[float],
    *,
    initial_distance: float = 45.0,
    vehicle: Vehicle | None = None,
    dt: float = 0.1,
    standstill_distance: float = 5.0,
    time_headway: float = 1.5,
) -> SimulationResult:
    """N+1 个速度样本对应 N 次控制。复制初始车辆，便于重复运行。"""
    if len(lead_speeds) < 2 or any(not isfinite(v) or v < 0 for v in lead_speeds):
        raise ValueError("至少需要两个非负有限的前车速度样本")
    if not all(map(isfinite, (dt, initial_distance, standstill_distance, time_headway))):
        raise ValueError("仿真参数必须为有限值")
    if dt <= 0 or standstill_distance < 0 or time_headway < 0:
        raise ValueError("控制周期须为正，静止间距和时距须非负")

    ego = copy(vehicle) if vehicle is not None else Vehicle(velocity=lead_speeds[0])
    lead_position = ego.position + initial_distance
    result = SimulationResult([])

    def record(t, speed):
        gap = lead_position - ego.position
        desired = standstill_distance + time_headway * ego.velocity
        relative = speed - ego.velocity
        obs = Observation(gap, desired, gap - desired,
                          relative - time_headway * ego.acceleration,
                          relative, ego.velocity, ego.acceleration, dt)
        result.rows.append(dict(
            time=t, lead_position=lead_position, lead_velocity=speed,
            ego_position=ego.position, **asdict(obs),
            obs_distance=gap, obs_relative_velocity=relative,
            obs_error=obs.error, obs_error_rate=obs.error_rate,
            control_input=None, applied_input=None, compute_time_ms=None,
        ))
        return obs

    for k, speed in enumerate(lead_speeds):
        obs = record(k * dt, speed)
        if obs.distance <= 0:
            result.status, result.reason = "collision", "净车距非正"
            break
        if k == len(lead_speeds) - 1:
            break
        try:
            if k == 0:
                controller.reset()
            start = perf_counter()
            command = float(controller.compute(obs))
            elapsed_ms = (perf_counter() - start) * 1000
            applied = ego.limit(command)
        except Exception as exc:
            result.status = "controller_error"
            result.reason = f"{type(exc).__name__}: {exc}"
            break

        result.rows[-1].update(control_input=command, applied_input=applied,
                               compute_time_ms=elapsed_ms)
        next_speed = lead_speeds[k + 1]
        lead_acc = (next_speed - speed) / dt
        hit = _collision_time(ego, applied, obs.distance, speed, lead_acc, dt)
        if hit is not None:
            ego.step(applied, hit)
            lead_position = ego.position
            record(k * dt + hit, speed + lead_acc * hit)
            result.status, result.reason = "collision", "两车接触"
            break
        ego.step(applied, dt)
        lead_position += 0.5 * (speed + next_speed) * dt
    return result
