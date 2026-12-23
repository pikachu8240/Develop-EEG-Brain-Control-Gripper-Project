"""Linear actuators with a self-locking screw, one per finger group."""
from __future__ import annotations

import numpy as np

from .hands import HandParams


class HandPlant:
    """Integrates all actuators of one device. State: travel s [mm] and speed v [mm/s]."""

    def __init__(self, p: HandParams, object_present: bool = True):
        self.p = p
        self.object_present = object_present
        self.reset()

    def reset(self) -> None:
        self.s = self.p.s_open.astype(float).copy()
        self.v = np.zeros_like(self.s)
        self.tip_force, self.rod_force = self.p.load(self.s, self.object_present)

    def measure(self) -> np.ndarray:
        """Position sensor reading (quantised) [mm]."""
        return np.round(self.s / self.p.resolution) * self.p.resolution

    @property
    def closure(self) -> float:
        """Mean closure of the four fingers [%]; 100 % = first contact."""
        return float(self.p.closure(self.s)[list(self.p.main)].mean())

    @property
    def grip(self) -> float:
        """Mean fingertip force of the four fingers [N]."""
        return float(self.tip_force[list(self.p.main)].mean())

    def advance(self, V: np.ndarray, dt: float) -> None:
        p = self.p
        speed = p.v0 * V / p.V_max
        push = V > 0                                                      # the load only slows the closing direction (self-locking screw)
        speed = np.where(push, np.maximum(0.0, speed - p.v0 / p.F0 * self.rod_force), speed)
        self.v += (dt / p.tau) * (speed - self.v)
        self.s = np.clip(self.s + self.v * dt, 0.0, p.stroke)
        self.tip_force, self.rod_force = p.load(self.s, self.object_present)
