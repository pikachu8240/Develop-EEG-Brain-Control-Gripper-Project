"""Safety supervisor and position control of the hand (one PID per actuator)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .config import FOCUSED, SLEEPY
from .emg import EmgCommand, EmgController
from .hands import HandParams

SOURCES = ("EEG", "EMG", "EEG+EMG")


class PID:
    """Discrete PID for one or several actuators: derivative on the measurement (filtered), saturated output,
    integration only when the output is not saturated and the error is small (anti-windup)."""

    def __init__(self, kp: float, ki: float, kd: float, dt: float, u_max: float, zone: float = 1.0, dead: float = 0.0, tau_d: float = 0.03):
        self.kp, self.ki, self.kd, self.dt, self.u_max = kp, ki, kd, dt, u_max
        self.zone, self.dead, self.tau_d = zone, dead, tau_d
        self.reset()

    def reset(self) -> None:
        self.I = 0.0
        self.d = 0.0
        self.y_prev = None

    def update(self, r, y):
        r, y = np.asarray(r, float), np.asarray(y, float)
        if self.y_prev is None:
            self.y_prev = y
        e = r - y
        self.d = (self.d + (self.dt / self.tau_d) * ((y - self.y_prev) / self.dt)) / (1.0 + self.dt / self.tau_d)
        self.y_prev = y
        raw = self.kp * e + self.I - self.kd * self.d
        u = np.clip(raw, -self.u_max, self.u_max)
        free = (u == raw) & (np.abs(e) < self.zone)
        self.I = np.where(free, np.clip(self.I + self.ki * e * self.dt, -4.0, 4.0), self.I)
        return np.where(np.abs(e) < self.dead, 0.0, u)


@dataclass
class Command:
    grasp: bool
    level: float          # 0..1, scales the fingertip force limit
    mode: str


class Supervisor:
    """Turns EEG decisions and the EMG command into one safe command. Priority (high to low):

         1 E-stop pressed                     -> open
         2 signal lost (electrode off)        -> open
         3 no data for `watchdog_s`           -> open
         4 Sleepy                             -> open (a drowsy user must not hold a grip)
         5 the selected source says grasp     -> close, every finger stops at its own force limit
         6 otherwise                          -> open

    Fusion (EEG+EMG): u = w uEMG + (1-w) uEEG. The muscle starts the grasp, both signals keep it, so the grasp stays when the
    muscle gets tired.
    """

    def __init__(self, source: str = "EEG", watchdog_s: float = 2.5, w: float = 0.6):
        self.source, self.watchdog_s, self.w = source, watchdog_s, w
        self.estop = False
        self.reset()

    def reset(self) -> None:
        self.state: Optional[int] = None
        self.eeg_lost = False
        self.t_eeg = 0.0
        self.t_emg = 0.0
        self.emg = EmgCommand()
        self.fused = 0.0
        self._hold = False
        self.mode = "init"

    def eeg_decision(self, t: float, decision) -> None:
        self.t_eeg = t
        self.eeg_lost = decision.signal_lost
        if decision.state is not None:
            self.state = decision.state

    def emg_sample(self, t: float, cmd: EmgCommand) -> None:
        self.t_emg = t
        self.emg = cmd

    def update(self, t: float) -> Command:
        use_eeg, use_emg = self.source != "EMG", self.source != "EEG"
        focus = self.state == FOCUSED
        if self.source == "EEG":
            grasp, level = focus, 1.0
        elif self.source == "EMG":
            grasp, level = self.emg.grasp, self.emg.level
        else:
            self.fused = self.w * self.emg.u + (1 - self.w) * float(focus)
            self._hold = self.fused > EmgController.OFF if self._hold else self.emg.grasp
            grasp, level = self._hold, max(self.emg.level, 0.85)
        eeg_dead = use_eeg and (self.eeg_lost or t - self.t_eeg > self.watchdog_s)
        emg_dead = use_emg and (self.emg.lost or t - self.t_emg > self.watchdog_s)
        if self.estop:
            grasp, mode = False, "E-STOP"
        elif (use_eeg and self.eeg_lost) or (use_emg and self.emg.lost):
            grasp, mode = False, "SIGNAL-LOST"
        elif (eeg_dead or emg_dead) and t > self.watchdog_s:
            grasp, mode = False, "WATCHDOG"
        elif use_eeg and self.state == SLEEPY:
            grasp, mode = False, "DROWSY-RELEASE"
        elif grasp:
            mode = "GRASP"
        elif self.source == "EEG" and self.state is None:
            mode = "init"
        else:
            mode = "OPEN"
        if not grasp:
            self._hold = False
        self.mode = mode
        return Command(grasp, level if grasp else 0.0, mode)


class HandController:
    """Reference generator with a force limit per finger, followed by the PID of every actuator.

    Sensor check: a broken force sensor wire (reading NaN) for 0.1 s, or an actuator that gets more than half of the voltage for
    0.4 s without moving and without any fingertip force, is a fault. The hand then opens slowly without feedback, stops, and stays
    open until the E-stop is pressed.
    """

    WIRE_S, STUCK_S = 0.1, 0.4

    def __init__(self, p: HandParams, dt: float):
        self.p, self.dt = p, dt
        self.pid = PID(p.kp, p.ki, p.kd, dt, p.V_max, dead=p.dead)
        self.reset()

    def reset(self) -> None:
        self.ref = self.p.s_open.astype(float).copy()
        self.goal = self.ref.copy()
        self.touch = np.zeros(self.ref.shape, bool)
        self.limiting = False
        self.started = False
        self.fault = ""
        self.fault_t = 0.0
        self.t_wire = 0.0
        self.t_stuck = np.zeros(self.ref.shape)
        self.V = np.zeros(self.ref.shape)
        self.pid.reset()

    def _check_sensors(self, measured: np.ndarray, tip_force: np.ndarray) -> None:
        dt = self.dt
        self.t_wire = self.t_wire + dt if np.isnan(tip_force).any() else 0.0
        stuck = (np.abs(self.V) > 0.5 * self.p.V_max) & (np.abs(measured - self.anchor) < 0.1) & ~(tip_force > 0.1)
        self.anchor = np.where(stuck, self.anchor, measured)
        self.t_stuck = np.where(stuck, self.t_stuck + dt, 0.0)
        if not self.fault and self.t_wire >= self.WIRE_S:
            self.fault, self.fault_t = "force sensor", 0.0
        if not self.fault and self.t_stuck.max() >= self.STUCK_S:
            self.fault, self.fault_t = "actuator or position sensor", 0.0

    def update(self, cmd: Command, measured: np.ndarray, tip_force: np.ndarray) -> np.ndarray:
        p, dt = self.p, self.dt
        if not self.started or (self.fault and cmd.mode == "E-STOP"):       # start (or start again) from the real position
            self.reset()
            self.started, self.ref, self.anchor = True, measured.astype(float).copy(), measured.copy()
        self._check_sensors(measured, tip_force)
        if self.fault:
            self.limiting = False
            self.fault_t += dt
            self.V = np.where(self.fault_t < 2.4 * p.stroke / p.v0, -0.5 * p.V_max, 0.0)
            return self.V
        tip_force = np.nan_to_num(tip_force)
        if cmd.grasp:
            limit = p.N_limit * max(cmd.level, 0.2)
            goal = p.s_closed.copy()
            at = tip_force > 0.95 * limit
            goal[at] = np.minimum(goal[at], measured[at])
            high = tip_force > 1.05 * limit
            goal[high] = measured[high] - 0.2
            ratio = float(tip_force.max()) / limit
            self.limiting = ratio > (0.60 if self.limiting else 0.80)       # hysteresis, so that the shown mode does not flicker
        else:
            goal, high, self.limiting = p.s_open.copy(), np.zeros(tip_force.shape, bool), False
        touch = tip_force > 0.1
        first = touch & ~self.touch                                         # contact brake: drop the tracking lag at the first contact
        self.ref[first] = np.minimum(self.ref[first], measured[first])
        self.touch = touch
        vmax = np.where(touch, p.v_touch, p.v_ref)                          # slow down after the first contact
        self.ref = self.ref + np.clip(goal - self.ref, -p.v_ref * dt, vmax * dt)
        self.ref[high] = np.minimum(self.ref[high], measured[high])
        self.goal = goal
        self.V = self.pid.update(self.ref, measured)
        return self.V
