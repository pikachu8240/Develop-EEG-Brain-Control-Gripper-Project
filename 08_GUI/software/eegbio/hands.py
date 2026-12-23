"""Parameters of the two devices (same values as 04_MATLAB, function `plant`).

Case 1  hand exoskeleton: HERO (Araujo et al. 2021, Front. Neurosci. 15:661569), 3 actuators that push (close) and pull (open) cables on the back of the hand.
Case 2  prosthetic hand: 5 linear actuators that bend the fingers through four-bar linkages (geometry read from the CAD).

Values marked [H] come from the HERO paper, [C] from the CAD files, [A] are design assumptions. Nothing is a measurement
of hardware built by the team.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple

import numpy as np


@dataclass
class HandParams:
    name: str
    actuators: Tuple[str, ...]            # one name per actuator
    main: Tuple[int, ...]                 # actuators of the four fingers (the last one moves the thumb)
    travel_name: str
    stroke: np.ndarray                    # actuator stroke [mm]
    s_open: np.ndarray                    # open hand [mm]
    s_contact: np.ndarray                 # travel at first contact with the object [mm]
    s_closed: np.ndarray                  # closing target without an object [mm]
    v0: float                             # no-load speed at V_max [mm/s]
    F0: np.ndarray                        # stall force at V_max [N]
    N_limit: float                        # fingertip force limit [N]
    v_ref: np.ndarray                     # reference speed before contact [mm/s], one per actuator
    v_touch: np.ndarray                   # reference speed after contact [mm/s], one per actuator
    kp: float                             # PID gains [V/mm], [V/(mm s)], [V s/mm]
    ki: float
    kd: float
    tau: float                            # actuator time constant [s]
    resolution: float                     # position sensor resolution [mm]
    dead: float                           # dead band of the controller [mm]
    V_max: float = 12.0
    watchdog_s: float = 2.5
    extra: dict = field(default_factory=dict)

    def load(self, s: np.ndarray, object_present: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """Fingertip force N [N] and actuator force [N] for the actuator travel s [mm]."""
        raise NotImplementedError

    def closure(self, s: np.ndarray) -> np.ndarray:
        """0 % = open hand, 100 % = first contact with the object."""
        return 100.0 * (s - self.s_open) / (self.s_contact - self.s_open)


class ExoskeletonParams(HandParams):
    def load(self, s, object_present=True):
        e = self.extra
        q = s / e["r"]                                                   # total flexion of the finger [rad]
        tone = e["tone"] * e["k"] * q * e["share_mcp"]                   # passive torque of the weak hand [N m]
        d = np.maximum(q - self.s_contact / e["r"], 0.0) if object_present else np.zeros_like(q)
        contact = 2.0 * e["kc"] * d                                      # torque of the object on the MCP joint [N m]
        cable = (tone + contact) / (e["r"] * 1e-3)
        return contact / (e["L_tip"] * 1e-3), e["fingers"] * cable / e["eta"]


class ProstheticHandParams(HandParams):
    def load(self, s, object_present=True):
        e = self.extra
        d = np.maximum(s - self.s_contact, 0.0) if object_present else np.zeros_like(s)
        n = e["kc"] * e["G"] * d                                         # contact stiffness x fingertip travel
        return n, np.minimum(n * e["G"], e["F_max"]) + e["friction"]     # virtual work: rod force = tip force x G


def exoskeleton() -> HandParams:
    stroke = np.array([50.0, 60.0, 40.0])                                # [H]
    rom = np.radians([260.0, 260.0, 150.0])                              # total flexion at full stroke [A]
    return ExoskeletonParams(
        name="Hand exoskeleton", actuators=("index + little", "middle + ring", "thumb"), main=(0, 1), travel_name="cable travel",
        stroke=stroke, s_open=np.zeros(3), s_contact=0.55 * stroke, s_closed=0.92 * stroke,
        v0=320 / 60 * 2.0, F0=np.full(3, 81.9), N_limit=3.0, v_ref=np.full(3, 9.0), v_touch=np.full(3, 4.0),   # M6x1 screw, 320 rpm at 6 V, 81.9 N at 12 V [H]
        kp=6.0, ki=1.5, kd=0.05, tau=0.05, resolution=0.05, dead=0.06,
        extra=dict(r=stroke / rom, share_mcp=90 / 260, k=0.25 / (np.pi / 2), tone=0.5, kc=0.10, L_tip=60.0,
                   fingers=np.array([2.0, 2.0, 1.0]), eta=float(np.exp(-0.150 * np.pi))))     # Bowden cable: mu = 0.150, 180 deg [H]


def prosthetic_hand() -> HandParams:
    G = np.array([1.95, 1.70, 1.95, 2.40, 5.39])                         # fingertip speed / rod speed [C]
    v_tip, v_tip_touch = 20.0, 2.6                                       # same fingertip speed for all fingers, before and after contact [mm/s] [A]
    contact = np.array([5.67, 7.80, 5.67, 4.32, 6.93])                   # 40 mm cylinder, thumb turned 50 deg [C]
    return ProstheticHandParams(
        name="Prosthetic hand", actuators=("index", "middle", "ring", "little", "thumb"), main=(0, 1, 2, 3), travel_name="rod extension",
        stroke=np.full(5, 20.0), s_open=np.full(5, 2.1), s_contact=contact, s_closed=contact + 4.0,
        v0=15.0, F0=np.full(5, 30 * 15 / (15 - 8)), N_limit=7.0, v_ref=v_tip / G, v_touch=v_tip_touch / G,     # PQ12-type actuator [A]
        kp=8.0, ki=2.0, kd=0.05, tau=0.04, resolution=0.02, dead=0.03,
        extra=dict(G=G, kc=2.0, friction=3.0, F_max=45.0))


CASES = {1: exoskeleton, 2: prosthetic_hand}
