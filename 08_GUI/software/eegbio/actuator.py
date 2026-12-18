"""Physics model of the assistive gripper: DC gear-motor + gearbox + jaw + object contact.

Motor/electronics numbers are *design assumptions* typical for a small 6 V gear-motor; the mechanical numbers
(J_load, arm, q_obj, q_max) now come from the CAD model in 03_CAD_SolidWorks (parametric, mass properties from
the solids). Nothing here is a measurement of hardware built by the team. They live in `GripperParams` so they can be replaced with datasheet or
identified values without touching any other code.

Equations (motor side, jaw angle q = theta_m / N):
    L di/dt          = V - R i - Ke w_m
    J_eq dw_m/dt     = Kt i - b_eq w_m - tau_load / (N * eta)
    tau_load         = tau_spring + tau_coulomb + tau_contact + tau_stops      (jaw side, N.m)
    force at fingertip F = tau_contact / arm_length
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class GripperParams:
    # --- DC motor (6 V micro gear-motor class)
    R: float = 3.0            # winding resistance [ohm]
    L: float = 0.8e-3         # winding inductance [H]
    Kt: float = 0.015         # torque constant [N.m/A]   (Ke = Kt in SI)
    Jm: float = 1.2e-6        # rotor inertia [kg m^2]
    bm: float = 2.0e-7        # rotor viscous friction [N.m.s/rad]
    # --- gearbox
    N: float = 100.0          # reduction ratio
    eta: float = 0.70         # gearbox efficiency (forward)
    # --- jaw / mechanism (jaw side)
    J_load: float = 7.05e-6   # jaw inertia reflected to q [kg m^2]  (CAD: 03_CAD_SolidWorks/cad_parameters.json)
    b_load: float = 4.0e-3    # jaw viscous friction [N.m.s/rad]
    k_spring: float = 0.02    # return spring [N.m/rad]
    tau_coulomb: float = 0.010  # dry friction [N.m]
    arm: float = 0.05816      # lever arm pivot -> contact point [m]  (CAD)
    q_max: float = 1.139      # mechanical stop: pad tips touch [rad]  (CAD)
    # --- object being grasped (soft object)
    q_obj: float = 0.55       # jaw angle at first contact [rad]
    k_obj: float = 8.0        # contact stiffness [N.m/rad]  (~ 1.25 N per degree... see report)
    c_obj: float = 0.05       # contact damping [N.m.s/rad]
    # --- electronics
    V_max: float = 6.0        # supply [V]
    I_max: float = 0.60       # driver current limit [A]  -> caps grip force (see F_max property)
    enc_counts_per_rad: float = 4800 / (2 * np.pi)   # 12 CPR x4 quadrature x N=100 on jaw side

    @property
    def Ke(self) -> float:
        return self.Kt

    @property
    def J_eq(self) -> float:
        return self.Jm + self.J_load / self.N ** 2

    @property
    def b_eq(self) -> float:
        return self.bm + self.b_load / self.N ** 2

    @property
    def F_max(self) -> float:
        """Max steady grip force allowed by the current limit [N]."""
        return (self.Kt * self.I_max * self.N * self.eta) / self.arm


class GripperPlant:
    """Integrates the electro-mechanical model with a small internal step (dt_plant)."""

    def __init__(self, p: GripperParams | None = None, object_present: bool = True, dt_plant: float = 1e-4):
        self.p = p or GripperParams()
        self.object_present = object_present
        self.dt = dt_plant
        self.reset()

    def reset(self, q0: float = 0.0) -> None:
        self.i = 0.0
        self.w = 0.0                 # motor speed [rad/s]
        self.th = q0 * self.p.N      # motor angle [rad]
        self.force = 0.0

    # jaw-side observables
    @property
    def q(self) -> float:
        return self.th / self.p.N

    @property
    def qd(self) -> float:
        return self.w / self.p.N

    def measure_q(self) -> float:
        """Encoder reading: quantised jaw angle."""
        c = self.p.enc_counts_per_rad
        return round(self.q * c) / c

    def _load_torque(self) -> float:
        p, q, qd = self.p, self.q, self.qd
        tau = p.k_spring * q + p.tau_coulomb * np.tanh(qd / 0.02)
        self.force = 0.0
        if self.object_present and q > p.q_obj:
            tc = p.k_obj * (q - p.q_obj) + p.c_obj * max(qd, 0.0)
            tau += tc
            self.force = tc / p.arm
        if q > p.q_max:
            tau += 300.0 * (q - p.q_max) + 2.0 * qd
        elif q < 0.0:
            tau += 300.0 * q + 2.0 * qd
        return float(tau)

    def advance(self, V_cmd: float, T: float) -> None:
        """Apply voltage V_cmd for T seconds (driver with current limiting)."""
        p = self.p
        n = max(1, int(round(T / self.dt)))
        h = T / n
        for _ in range(n):
            # current-limiting H-bridge: keep steady-state current within +-I_max
            lo, hi = p.Ke * self.w - p.R * p.I_max, p.Ke * self.w + p.R * p.I_max
            V = min(max(V_cmd, lo), hi)
            V = min(max(V, -p.V_max), p.V_max)
            di = (V - p.R * self.i - p.Ke * self.w) / p.L
            self.i += h * di
            tau_load = self._load_torque()
            dw = (p.Kt * self.i - p.b_eq * self.w - tau_load / (p.N * p.eta)) / p.J_eq
            self.w += h * dw
            self.th += h * self.w
