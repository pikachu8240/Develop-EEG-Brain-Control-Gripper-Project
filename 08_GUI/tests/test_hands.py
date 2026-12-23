"""Unit tests of the two devices, the supervisor and the simulated EMG.

Run from 08_GUI:   python -m pytest tests -q
"""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "software"))

from eegbio.config import FOCUSED, RELAXED, SLEEPY      # noqa: E402
from eegbio.emg import FC, EmgController               # noqa: E402
from eegbio.hands import CASES                         # noqa: E402
from eegbio.simulation import simulate                 # noqa: E402

both_cases = pytest.mark.parametrize("case", [1, 2])


def eeg(schedule, t_end, stop=None):
    """One decision per second. schedule: list of (start time, state)."""
    out = []
    for t in np.arange(0.0, t_end, 1.0):
        if stop is not None and t > stop:
            break
        state = [s for a, s in schedule if a <= t][-1]
        out.append(SimpleNamespace(t=float(t), state=state, signal_lost=False))
    return out


def fingers(params, r):
    return r["tip_force"][:, list(params.main)]


@both_cases
def test_focus_closes_the_hand_and_relax_opens_it(case):
    p = CASES[case]()
    r = simulate(p, 25, eeg([(0, RELAXED), (3, FOCUSED), (15, RELAXED)], 25))
    holding = (r["t"] > 10) & (r["t"] < 14.5)
    assert (fingers(p, r)[holding] > 0.5 * p.N_limit).all()
    assert r["closure"][-1] < 2.0
    assert fingers(p, r)[-1].max() == 0.0


@both_cases
def test_fingertip_force_stays_near_the_limit(case):
    p = CASES[case]()
    r = simulate(p, 15, eeg([(0, FOCUSED)], 15))
    assert r["tip_force"].max() < 1.15 * p.N_limit
    assert (r["rod_force"].max(axis=0) <= p.F0).all()


@both_cases
def test_estop_opens_and_wins_over_focus(case):
    p = CASES[case]()
    r = simulate(p, 15, eeg([(0, FOCUSED)], 15), estop=[(10, 15)])
    assert r["mode"][-1] == "E-STOP"
    assert r["tip_force"][-1].max() == 0.0


@both_cases
def test_watchdog_opens_when_the_decisions_stop(case):
    p = CASES[case]()
    r = simulate(p, 15, eeg([(0, FOCUSED)], 15, stop=8))
    fired = r["t"][r["mode"] == "WATCHDOG"][0]
    assert fired == pytest.approx(8 + p.watchdog_s, abs=0.05)
    assert r["tip_force"][-1].max() == 0.0


@both_cases
def test_drowsy_user_cannot_hold_a_grip(case):
    p = CASES[case]()
    r = simulate(p, 15, eeg([(0, FOCUSED), (9, SLEEPY)], 15))
    assert r["mode"][-1] == "DROWSY-RELEASE"
    assert r["tip_force"][-1].max() == 0.0


def test_emg_rest_never_closes_and_short_twitches_are_ignored():
    for seed in range(20):
        emg = EmgController(seed)
        assert not any(emg.update(0.0).grasp for _ in range(10 * FC))
        assert not any(emg.update(0.5 if k < 0.12 * FC else 0.0).grasp for k in range(FC))


def test_emg_contraction_closes_and_relaxing_opens():
    emg = EmgController()
    assert [emg.update(0.6).grasp for _ in range(FC)][-1]
    assert not [emg.update(0.0).grasp for _ in range(FC)][-1]


@both_cases
def test_stronger_contraction_gives_a_stronger_grip(case):
    p = CASES[case]()
    grip = [simulate(p, 12, effort=lambda t, e=e: e if t > 1 else 0.0, source="EMG")["grip"][-1] for e in (0.4, 0.9)]
    assert grip[1] > 1.3 * grip[0] > 0


@both_cases
def test_fusion_keeps_the_grasp_when_the_muscle_gets_tired(case):
    p = CASES[case]()
    tired = lambda t: 0.6 if 1 < t < 8 else 0.03        # noqa: E731
    r = simulate(p, 14, eeg([(0, RELAXED), (4, FOCUSED)], 14), effort=tired, source="EEG+EMG")
    alone = simulate(p, 14, effort=tired, source="EMG")
    assert r["grip"][-1] > 0.5 * p.N_limit
    assert alone["grip"][-1] == 0.0


@both_cases
def test_electrode_off_opens_the_hand(case):
    p = CASES[case]()
    r = simulate(p, 14, effort=lambda t: 0.6, source="EMG", emg_lost=[(10, 14)])
    assert r["mode"][-1] == "SIGNAL-LOST"
    assert r["tip_force"][-1].max() == 0.0
