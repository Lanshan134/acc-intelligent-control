"""纵向车辆模型，采用 SI 单位。"""
from dataclasses import dataclass
from math import expm1, isfinite, log1p


def first_nonpositive(value, left, right):
    """在单调下降区间内定位首次过零，调用方保证端点异号。"""
    for _ in range(55):
        mid = (left + right) / 2
        if value(mid) > 0:
            left = mid
        else:
            right = mid
    return right


@dataclass
class Vehicle:
    position: float = 0.0
    velocity: float = 0.0
    acceleration: float = 0.0
    tau: float = 0.5
    min_acceleration: float = -5.0
    max_acceleration: float = 3.0

    def __post_init__(self):
        if not all(isfinite(x) for x in vars(self).values()):
            raise ValueError("车辆初始状态与参数必须为有限值")
        if self.tau <= 0 or self.velocity < 0:
            raise ValueError("时间常数须为正，车速须非负")
        if not self.min_acceleration < 0 < self.max_acceleration:
            raise ValueError("加速度下限须为负，上限须为正")

    def limit(self, control):
        if not isfinite(control):
            raise ValueError("加速度指令必须为有限值")
        return min(self.max_acceleration, max(self.min_acceleration, control))

    def _motion(self, u, t):
        """恒定限幅指令下的自由运动解析解，尚未施加停车约束。"""
        response = -expm1(-t / self.tau)
        transient = (self.acceleration - u) * self.tau
        position = (self.position + self.velocity * t + 0.5 * u * t**2
                    + transient * (t - self.tau * response))
        velocity = self.velocity + u * t + transient * response
        acceleration = self.acceleration + (u - self.acceleration) * response
        return position, velocity, acceleration

    def _stop_time(self, u, dt):
        # 正指令下，残余制动可能让车辆先停下再起步。
        if self.velocity == 0 and self.acceleration <= 0:
            if self.acceleration < 0 or u <= 0:
                return 0.0
        if min(self.acceleration, u) >= 0:
            return None
        end = dt
        if self.acceleration < 0 < u:
            end = min(dt, self.tau * log1p(-self.acceleration / u))
        if self._motion(u, end)[1] > 0:
            return None
        return first_nonpositive(lambda t: self._motion(u, t)[1], 0, end)

    def step(self, control: float, dt: float) -> None:
        """保持指令 dt 秒，原地更新位置、速度和实际加速度。"""
        if not isfinite(dt) or dt <= 0:
            raise ValueError("dt 必须为正的有限值")
        u = self.limit(control)
        stop = self._stop_time(u, dt)
        if stop is not None:
            self.position = self._motion(u, stop)[0]
            self.velocity = self.acceleration = 0.0
            if u <= 0:
                return
            dt -= stop
        self.position, self.velocity, self.acceleration = self._motion(u, dt)
