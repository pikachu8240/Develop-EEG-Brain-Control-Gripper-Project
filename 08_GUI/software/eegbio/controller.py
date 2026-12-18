"""Closed-loop position control + safety supervisor for the gripper."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .config import FOCUSED, RELAXED, SLEEPY


class PID:
    """Discrete PID, derivative on measurement (no kick on setpoint steps), filtered derivative,
    clamping + integral-separation anti-windup, saturated output."""

    def __init__(self, kp: float, ki: float, kd: float, dt: float, u_max: float, n_filt: float = 50.0):
        self.kp, self.ki, self.kd, self.dt, self.u_max, self.n = kp, ki, kd, dt, u_max, n_filt
        self.i_zone = 0.10   # rad
        self.reset()

    def reset(self) -> None:
        self.I = 0.0
        self.d_state = 0.0
        self.y_prev: Optional[float] = None

    def update(self, r: float, y: float, sat_hint: bool = False) -> float:
        """`sat_hint`: the driver is current-limiting (invisible to the PID) -> treat as saturated."""
        e = r - y
        if self.y_prev is None:
            self.y_prev = y
        # filtered derivative of the measurement:  D = -Kd * s/(1+s/N) y
        a = self.n * self.dt / (1.0 + self.n * self.dt)
        dy = (y - self.y_prev) / self.dt
        self.d_state += a * (dy - self.d_state)
        self.y_prev = y
        u_unsat = self.kp * e + self.I - self.kd * self.d_state
        u = float(np.clip(u_unsat, -self.u_max, self.u_max))
        # conditional integration (clamping anti-windup): freeze I while saturated and e pushes further in
        saturated = ((u != u_unsat) and (np.sign(e) == np.sign(u_unsat))) or (sat_hint and np.sign(e) * np.sign(self.I + 1e-12) >= 0 and abs(e) > 0.02)
        # integral separation: only integrate close to the setpoint (stops wind-up while squeezing an object)
        if not saturated and abs(e) < self.i_zone:
            self.I = float(np.clip(self.I + self.dt * self.ki * e, -2.0, 2.0))
        return u


class SetpointShaper:
    """Rate-limited, smoothed reference so the jaw never receives a hard step (comfort + safety)."""

    def __init__(self, dt: float, vmax: float = 1.5, tau: float = 0.08):
        self.dt, self.vmax, self.tau = dt, vmax, tau
        self.r = 0.0
        self._f = 0.0

    def reset(self, r0: float = 0.0) -> None:
        self.r = self._f = r0

    def update(self, target: float) -> float:
        step = np.clip(target - self.r, -self.vmax * self.dt, self.vmax * self.dt)
        self.r += step
        self._f += (self.r - self._f) * self.dt / self.tau
        return self._f


@dataclass
class SupervisorCfg:
    q_open: float = 0.0
    q_grasp: float = 0.60          # commanded closure; object touches at 0.55 rad -> ~5 N soft hold
    f_limit: float = 7.0           # N: hard software force ceiling (below the current-limit capability)
    watchdog_s: float = 2.5        # no EEG decision for this long -> open


class Supervisor:
    """Maps EEG decisions to a jaw target with fail-safe rules. Priority (high -> low):
         1 E-stop pressed             -> open
         2 watchdog / EEG signal lost -> open
         3 SLEEPY (drowsy user)       -> open  (a drowsy user must not hold a grip)
         4 FOCUSED                    -> grasp (force capped by f_limit)
         5 RELAXED                    -> open
         6 no confirmed state yet     -> keep current target
    """

    def __init__(self, cfg: SupervisorCfg | None = None):
        self.cfg = cfg or SupervisorCfg()
        self.base = self.cfg.q_open       # target requested by the EEG state
        self.backoff = 0.0                # extra opening applied while force > limit
        self.mode = "init"
        self.estop = False
        self.last_decision_t = 0.0
        self._signal_lost = False

    @property
    def target(self) -> float:
        return max(self.cfg.q_open, self.base - self.backoff)

    def update(self, t: float, decision, force: float, dt: float = 1e-3) -> float:
        """`decision` is a new Decision or None (call every control tick; None = nothing new)."""
        c = self.cfg
        if decision is not None:
            self.last_decision_t = t
            self._signal_lost = decision.signal_lost
            st = decision.state
            if st == SLEEPY:
                self.base, self._eeg_mode = c.q_open, "DROWSY-RELEASE"
            elif st == FOCUSED:
                self.base, self._eeg_mode = c.q_grasp, "GRASP"
            elif st == RELAXED:
                self.base, self._eeg_mode = c.q_open, "OPEN"
            elif not hasattr(self, "_eeg_mode"):
                self._eeg_mode = "init"
        eeg_mode = getattr(self, "_eeg_mode", "init")

        if self.estop:
            self.mode, self.base = "E-STOP", c.q_open
        elif t - self.last_decision_t > c.watchdog_s and t > c.watchdog_s:
            self.mode, self.base = "WATCHDOG", c.q_open
        elif self._signal_lost:
            self.mode, self.base = "SIGNAL-LOST", c.q_open
        else:
            self.mode = eeg_mode
        # force ceiling: progressively back the command off while the measured force is too high
        if force > c.f_limit:
            self.backoff += 0.5 * dt
        elif force < 0.8 * c.f_limit:
            self.backoff = max(0.0, self.backoff - 0.25 * dt)
        if self.backoff > 0 and self.mode == "GRASP":
            self.mode = "GRASP-FORCE-LIMIT"
        return self.target
