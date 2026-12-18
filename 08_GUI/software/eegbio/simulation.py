"""Closed-loop simulation: EEG decisions -> supervisor -> shaper -> PID -> driver -> gripper."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

import numpy as np

from .actuator import GripperParams, GripperPlant
from .controller import PID, SetpointShaper, Supervisor, SupervisorCfg

DT = 1e-3          # control period 1 kHz
LOG_EVERY = 10     # log at 100 Hz


@dataclass
class Gains:
    kp: float
    ki: float
    kd: float

    def as_dict(self) -> Dict[str, float]:
        return {"kp": self.kp, "ki": self.ki, "kd": self.kd}


def simulate(decisions: Sequence, t_end: float, gains: Gains, params: GripperParams | None = None,
             object_present: bool = True, shaper: bool = True, sup_cfg: SupervisorCfg | None = None,
             estop_at: Optional[Iterable[tuple]] = None) -> Dict[str, np.ndarray]:
    """`decisions`: time-ordered `Decision`s (any object with .t .state .signal_lost).
    `estop_at`: iterable of (t_press, t_release)."""
    p = params or GripperParams()
    plant = GripperPlant(p, object_present=object_present)
    pid = PID(gains.kp, gains.ki, gains.kd, DT, p.V_max)
    shp = SetpointShaper(DT) if shaper else None
    sup = Supervisor(sup_cfg)
    estops = list(estop_at or [])
    modes: List[str] = []
    log = {k: [] for k in ("t", "target", "ref", "q", "i", "V", "force", "state")}
    di, nd = 0, len(decisions)
    n = int(round(t_end / DT))
    cur_state = np.nan
    prev_tgt = sup.target
    for k in range(n):
        t = k * DT
        new = None
        while di < nd and decisions[di].t <= t:
            new = decisions[di]
            if new.state is not None:
                cur_state = new.state
            di += 1
        sup.estop = any(a <= t < b for a, b in estops)
        tgt = sup.update(t, new, plant.force, DT)
        if abs(tgt - prev_tgt) > 0.05:   # new command: drop the integrator (it holds the OLD grip torque)
            pid.I = 0.0
        prev_tgt = tgt
        ref = shp.update(tgt) if shp else tgt
        V = pid.update(ref, plant.measure_q(), sat_hint=abs(plant.i) >= 0.95 * p.I_max)
        plant.advance(V, DT)
        if k % LOG_EVERY == 0:
            for key, val in zip(log, (t, tgt, ref, plant.q, plant.i, V, plant.force, cur_state)):
                log[key].append(val)
            modes.append(sup.mode)
    out = {k: np.asarray(v, float) for k, v in log.items()}
    out["mode"] = np.asarray(modes)
    return out


def step_metrics(t: np.ndarray, y: np.ndarray, r: float, y0: float = 0.0) -> Dict[str, float]:
    """Classical step-response figures. y/r in rad."""
    amp = r - y0
    def first_cross(frac):
        idx = np.where((y - y0) >= frac * amp)[0]
        return t[idx[0]] if idx.size else float("nan")
    tr = first_cross(0.9) - first_cross(0.1)
    overshoot = max(0.0, (y.max() - r) / amp * 100)
    band = 0.02 * abs(amp)
    out_of_band = np.where(np.abs(y - r) > band)[0]
    ts = t[out_of_band[-1]] if out_of_band.size else 0.0
    return {"rise_time_s": float(tr), "overshoot_pct": float(overshoot), "settling_2pct_s": float(ts),
            "steady_state_error_rad": float(abs(r - y[-int(0.1 * len(y)):].mean()))}


def load_gains() -> "Gains":
    """Gains selected by tune_pid.py (10_Mechatronics_Simulation/pid_gains.json); safe default otherwise."""
    import json
    from .config import SIM_DIR
    f = SIM_DIR / "pid_gains.json"
    if f.exists():
        return Gains(**json.loads(f.read_text())["selected_gains"])
    return Gains(10.7, 0.5, 0.05)
