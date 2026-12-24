"""Closed-loop simulation: EEG decisions and/or muscle effort -> supervisor -> PID -> actuators -> hand and object."""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .actuator import HandPlant
from .controller import HandController, Supervisor
from .emg import FC, EmgController
from .hands import HandParams

DT = 0.005          # control period [s]
LOG_EVERY = 4       # log at 50 Hz


class HandSimulator:
    """One device with its supervisor. Used by the application (live) and by `simulate` (batch)."""

    def __init__(self, params: HandParams, source: str = "EEG", object_present: bool = True):
        self.p = params
        self.plant = HandPlant(params, object_present)
        self.ctrl = HandController(params, DT)
        self.sup = Supervisor(source, params.watchdog_s)
        self.emg = EmgController()
        self.effort = 0.0                 # muscle effort of the user, 0..1
        self.emg_lost = False
        self.emg_connected = True
        self.emg_measured: Optional[Tuple[float, float]] = None      # envelope [V] and command of a connected board, None = simulated EMG
        self.t = 0.0
        self.k = 0
        self.force_gain = 1.0             # force sensor error: 0.8 = the sensor reads 20 % too low, NaN = broken wire
        self.force_delay = 0              # force sensor delay in control periods
        self.supply = 1.0                 # battery voltage / 12 V
        self.position_stuck = False       # the position sensor keeps its last value
        self._forces, self._seen = [], self.plant.measure()
        self.V = np.zeros(len(params.stroke))
        self._emg_every = int(round(1.0 / (FC * DT)))

    def step(self, decision=None) -> None:
        if decision is not None:
            self.sup.eeg_decision(self.t, decision)
        if self.k % self._emg_every == 0 and self.emg_connected:
            self.sup.emg_sample(self.t, self.emg.update(self.effort, self.emg_lost, self.emg_measured))
        self.cmd = self.sup.update(self.t)
        self._forces.append(self.plant.tip_force * self.force_gain)
        del self._forces[:-1 - self.force_delay]
        if not self.position_stuck:
            self._seen = self.plant.measure()
        self.V = self.ctrl.update(self.cmd, self._seen, self._forces[0])
        if self.ctrl.limiting and self.cmd.mode == "GRASP":
            self.sup.mode = "GRASP-FORCE-LIMIT"
        if self.ctrl.fault:
            self.sup.mode = "SENSOR-FAULT"
        self.plant.advance(self.V * self.supply, DT)
        self.k += 1
        self.t = self.k * DT


def simulate(params: HandParams, t_end: float, decisions: Sequence = (), effort: Optional[Callable[[float], float]] = None, source: str = "EEG",
             object_present: bool = True, estop: Sequence[Tuple[float, float]] = (), emg_lost: Sequence[Tuple[float, float]] = (),
             emg_cut: Sequence[Tuple[float, float]] = (), fault: Optional[Callable[["HandSimulator"], None]] = None) -> Dict[str, np.ndarray]:
    """`decisions`: time-ordered EEG decisions (objects with .t .state .signal_lost). `effort`: muscle effort 0..1 as a function of time.
    `estop`, `emg_lost`, `emg_cut`: lists of (start, end) in seconds. `fault`: called before every step, may change the simulator."""
    sim = HandSimulator(params, source, object_present)
    inside = lambda spans, t: any(a <= t < b for a, b in spans)            # noqa: E731
    log: Dict[str, List] = {k: [] for k in ("t", "s", "ref", "V", "tip_force", "rod_force", "closure", "grip", "envelope", "u")}
    modes, i = [], 0
    for _ in range(int(round(t_end / DT))):
        new = None
        while i < len(decisions) and decisions[i].t <= sim.t:
            new, i = decisions[i], i + 1
        sim.sup.estop = inside(estop, sim.t)
        sim.emg_lost, sim.emg_connected = inside(emg_lost, sim.t), not inside(emg_cut, sim.t)
        sim.effort = effort(sim.t) if effort else 0.0
        if fault:
            fault(sim)
        sim.step(new)
        if sim.k % LOG_EVERY == 0:
            pl = sim.plant
            for key, val in zip(log, (sim.t, pl.s.copy(), sim.ctrl.ref.copy(), sim.V.copy(), pl.tip_force.copy(), pl.rod_force.copy(), pl.closure, pl.grip,
                                      sim.emg.envelope, sim.sup.emg.u)):
                log[key].append(val)
            modes.append(sim.sup.mode)
    out = {k: np.asarray(v, float) for k, v in log.items()}
    out["mode"] = np.asarray(modes)
    return out


def step_metrics(t: np.ndarray, y: np.ndarray, r: float, y0: float = 0.0) -> Dict[str, float]:
    """Rise time, overshoot, settling time and steady-state error of a step response (y and r in the same unit)."""
    amp = r - y0

    def first_cross(frac):
        idx = np.where((y - y0) >= frac * amp)[0]
        return t[idx[0]] if idx.size else float("nan")
    overshoot = max(0.0, (y.max() - r) / amp * 100)
    out_of_band = np.where(np.abs(y - r) > 0.02 * abs(amp))[0]
    return {"rise_time_s": float(first_cross(0.9) - first_cross(0.1)), "overshoot_pct": float(overshoot),
            "settling_2pct_s": float(t[out_of_band[-1]]) if out_of_band.size else 0.0,
            "steady_state_error": float(abs(r - y[-max(1, int(0.1 * len(y))):].mean()))}
