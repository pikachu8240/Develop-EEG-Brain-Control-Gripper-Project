"""Simulated surface EMG and the close/open command made from it. No EMG was recorded in this project.

Signal chain (values of the MyoWare 2.0 guide): electrodes -> band-pass 20.8-498.4 Hz -> rectifier -> 3.6 Hz envelope -> 12-bit ADC of the ESP32 (3.3 V).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np

FS = 2000            # simulation rate of the EMG [Hz]
FC = 100             # rate at which the ESP32 reads the envelope [Hz]


def low_pass(x: np.ndarray, a: float, y0: float) -> np.ndarray:
    """First-order low-pass y[n] = y[n-1] + a (x[n] - y[n-1])."""
    y, b = y0, 1.0 - a
    out = np.empty(x.size)
    for i, v in enumerate(x.tolist()):
        y = a * v + b * y
        out[i] = y
    return out


@dataclass
class EmgCommand:
    u: float = 0.0            # normalised envelope, 0 = rest, 1 = maximum contraction
    grasp: bool = False
    level: float = 0.0        # 0..1, how strongly the user contracts
    lost: bool = False        # electrode off (envelope at the supply rail)


class EmgSensor:
    """Produces one envelope sample [V] every 10 ms from the muscle effort (0..1)."""

    HP, LP, ENV = 20.8, 498.4, 3.6
    GAIN = 200 * 30                    # ENV gain with a 30 kOhm potentiometer
    MVC_MV, BASE_MV, MAINS_MV = 0.50, 0.010, 0.015      # assumptions [mV]
    VS, ADC = 3.3, 4095                # supply of the sensor and 12-bit converter of the ESP32

    def __init__(self, seed: int = 101):
        self.rng = np.random.default_rng(seed)
        self.n = FS // FC
        self.act = 0.0
        self.t = 0.0
        self.k = 0
        self.z = {name: 0.0 for name in ("a", "b", "c", "d", "e")}
        self.scale = 1.0 / self._noise_std()

    @staticmethod
    def _alpha(f: float) -> float:
        return 1.0 - float(np.exp(-2 * np.pi * f / FS))

    def _lp(self, x, f, key):
        y = low_pass(x, self._alpha(f), self.z[key])
        self.z[key] = float(y[-1])
        return y

    def _hp(self, x, f, key):
        return x - self._lp(x, f, key)

    def _shape(self, g, k1="a", k2="b"):
        """Energy mostly between 30 and 150 Hz, like surface EMG."""
        return self._lp(self._hp(g, 30.0, k1), 150.0, k2)

    def _noise_std(self) -> float:
        s = float(np.std(self._shape(self.rng.standard_normal(4 * FS))))
        self.z["a"] = self.z["b"] = 0.0
        return s

    def sample(self, effort: float) -> float:
        n = self.n
        tau = 0.06 if effort >= self.act else 0.09                         # muscle activation, rise and fall time [s]
        k = np.exp(-np.arange(1, n + 1) / FS / tau)
        act = effort + (self.act - effort) * k
        self.act = float(act[-1])
        t = self.t + np.arange(n) / FS
        self.t += n / FS
        raw = (self.MVC_MV * act * self._shape(self.rng.standard_normal(n)) * self.scale
               + self.BASE_MV * self.rng.standard_normal(n) + self.MAINS_MV * np.sin(2 * np.pi * 50 * t))
        x = self._lp(self._hp(raw, self.HP, "c"), self.LP, "d")
        y = float(self._lp(np.abs(x), self.ENV, "e")[-1]) * 1e-3 * self.GAIN
        return round(min(max(y, 0.0), self.VS) / self.VS * self.ADC) / self.ADC * self.VS


class EmgController:
    """Calibration (rest and maximum contraction) and hysteresis: contract = close, relax = open."""

    ON, OFF, HOLD_S = 0.20, 0.12, 0.25     # thresholds and confirmation time (0.15 s let half of the 0.12 s twitches through)

    def __init__(self, seed: int = 101):
        cal = EmgSensor(seed)
        rest = [cal.sample(0.0) for _ in range(5 * FC)]
        mvc = [cal.sample(1.0) for _ in range(3 * FC)]
        self.rest, self.mvc = float(np.mean(rest[len(rest) // 2:])), float(np.mean(mvc[len(mvc) // 2:]))
        self.sensor = EmgSensor(seed + 1)
        self.reset()

    def reset(self) -> None:
        self.grasp = False
        self.count = 0
        self.envelope = 0.0

    def update(self, effort: float, lost: bool = False, measured: Optional[Tuple[float, float]] = None) -> EmgCommand:
        """Call every 10 ms. `measured` = (envelope [V], command) of a connected board; without it the sensor is simulated from `effort`."""
        if measured is not None:
            self.envelope, u = measured[0], min(max(float(measured[1]), 0.0), 1.2)
        else:
            self.envelope = self.sensor.VS if lost else self.sensor.sample(effort)
            u = float(np.clip((self.envelope - self.rest) / (self.mvc - self.rest), 0.0, 1.2))
        if lost:
            self.grasp, self.count = False, 0
            return EmgCommand(u=0.0, lost=True)
        want = u < self.OFF if self.grasp else u > self.ON
        self.count = self.count + 1 if want else 0
        if self.count >= self.HOLD_S * FC:
            self.grasp, self.count = not self.grasp, 0
        level = min(max((u - 0.10) / 0.70, 0.2), 1.0) if self.grasp else 0.0
        return EmgCommand(u=u, grasp=self.grasp, level=level)
