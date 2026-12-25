"""Tests of the ESP32 sketches on a PC. Every sketch is compiled with g++ and runs against the same simulated hand as the application.

    python -m pytest Codes/Test_on_PC -q          (needs g++, numpy, pytest)

They check the logic of the code. They do not replace a test on the real board.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "08_GUI" / "software"))

from eegbio.emg import EmgController                       # noqa: E402
from eegbio.features import feature_vector                 # noqa: E402
from eegbio.hands import CASES                             # noqa: E402
from eegbio.io import load_recording                       # noqa: E402

FOLDER = {1: "Case1_Hand_Exoskeleton", 2: "Case2_Prosthetic_Hand"}
BUILD = Path(tempfile.mkdtemp())
cases = pytest.mark.parametrize("case", [1, 2])


def build(case, signal, *flags):
    exe = BUILD / f"case{case}_{signal}{'_f' if flags else ''}"
    if not exe.exists():
        name = f"Case{case}_{signal}_ESP32"
        ino = HERE.parent / FOLDER[case] / signal / name / f"{name}.ino"
        subprocess.run(["g++", "-std=c++17", "-O2", f"-I{HERE}", f'-DSKETCH="{ino}"', *flags, str(HERE / "host.cpp"), "-o", str(exe)], check=True)
    return exe


class Run:
    def __init__(self, case, signal, t_end, eeg=None, emg=None, estop=(), cut=(), stuck=(), no_object=(), commands=None, args=()):
        t = np.arange(0, t_end, 0.01)
        inside = lambda spans, x: int(any(a <= x < b for a, b in spans))         # noqa: E731
        lines = []
        for k, x in enumerate(t):
            line = f"{eeg[k] if eeg is not None else 1.5} {emg[k] if emg is not None else 160} {inside(estop, x)} {inside(cut, x)} {inside(stuck, x)} {1 - inside(no_object, x)}"
            lines.append(line + (f" {commands[k]}" if commands and k in commands else ""))
        r = subprocess.run([build(case, signal), *map(str, args)], input="\n".join(lines), capture_output=True, text=True, check=True)
        rows = [q.split() for q in r.stdout.splitlines()]
        n = (len(rows[0]) - 2) // 3
        self.t = np.array([float(q[0]) for q in rows])
        self.mode = np.array([q[1] for q in rows])
        a = np.array([[float(z) for z in q[2:]] for q in rows])
        self.s, self.force, self.volt = a[:, :n], a[:, n:2 * n], a[:, 2 * n:]
        self.serial = r.stderr


def pc_state(plan, t_end):
    """The PC sends one state per second, like the application does."""
    return {int(100 * t): f"state {[s for a, s in plan if a <= t][-1]}" for t in np.arange(0, t_end, 1.0)}


def contraction(effort, t_end, seed=3):
    """Envelope of the simulated sensor [mV] and the calibration values of the same user."""
    c = EmgController(seed)
    return [1000 * c.sensor.sample(effort(t)) for t in np.arange(0, t_end, 0.01)], (1000 * c.rest, 1000 * c.mvc)


# ------------------------------------------------------------------------------------------------ EEG
def test_features_are_the_same_as_in_python():
    rec = load_recording(ROOT / "09_Data" / "raw_recordings" / "eeg_20261202_182556.csv")
    exe, fs = build(1, "EEG", "-DFEATURES"), 250 / 7
    for start in range(200, rec.n - 107, 400):
        w = rec.volts[start:start + 107]
        r = subprocess.run([exe, str(fs)], input=" ".join(f"{x:.6f}" for x in w), capture_output=True, text=True, check=True)
        got, want = np.array(r.stdout.split(), float), feature_vector(w, fs)
        assert np.allclose(got, want, rtol=2e-2, atol=2e-2), (start, got - want)


def test_eeg_firmware_decides_like_the_matlab_code_on_the_recording():
    """The recording is played into the ADC. The firmware samples at another rate, so some windows may differ."""
    csv = np.genfromtxt(ROOT / "04_MATLAB" / FOLDER[1] / "EEG" / "results" / "decisions.csv", delimiter=",", names=True)
    rec = load_recording(ROOT / "09_Data" / "raw_recordings" / "eeg_20261202_182556.csv")
    T = min(rec.duration_s, 120.0)
    grid = np.arange(0, T, 0.01)
    volts = rec.volts[np.minimum((grid * rec.fs).astype(int), rec.n - 1)]
    r = Run(1, "EEG", T, eeg=volts)
    state = np.array([[float(z) for z in (q.split(",")[1], q.split(",")[3])] for q in r.serial.splitlines() if q.startswith("#S")])
    t = np.arange(10, T - 2, 1.0)
    mine = np.array([state[np.searchsorted(state[:, 0], x) - 1, 1] for x in t])
    ref = np.array([csv["state"][np.searchsorted(csv["time_s"], x) - 1] for x in t])
    ok = ~np.isnan(ref)
    assert np.mean(mine[ok] == ref[ok]) > 0.75
    assert not set(r.mode) & {"SENSOR-FAULT", "WATCHDOG"}


@cases
def test_flat_eeg_is_a_lost_signal_and_the_hand_stays_open(case):
    r = Run(case, "EEG", 14)
    assert r.mode[-1] == "SIGNAL-LOST"
    assert r.force.max() == 0


# ------------------------------------------------------------------------------------------------ hand control
@cases
def test_pc_state_closes_and_opens_with_the_force_limit(case):
    p = CASES[case]()
    r = Run(case, "EEG", 24, commands=pc_state([(0, 0), (2, 1), (16, 0)], 24))
    hold = (r.t > 12) & (r.t < 16)
    assert r.force[hold][:, list(p.main)].min() > 0.5 * p.N_limit
    assert r.force.max() < 1.15 * p.N_limit
    assert r.force[-1].max() == 0
    assert "GRASP-FORCE-LIMIT" in r.mode


@cases
def test_estop_opens_the_hand(case):
    r = Run(case, "EEG", 18, commands=pc_state([(0, 1)], 18), estop=[(12, 18)])
    assert r.mode[-1] == "E-STOP"
    assert r.force[r.t > 14.2].max() == 0


@cases
def test_broken_force_wire_and_estop_reset(case):
    p = CASES[case]()
    r = Run(case, "EEG", 34, commands=pc_state([(0, 1)], 34), cut=[(12, 14)], estop=[(20, 21)])
    assert set(r.mode[(r.t > 12.3) & (r.t < 20)]) == {"SENSOR-FAULT"}
    assert r.force[(r.t > 17) & (r.t < 20)].max() == 0
    assert r.force[-1].max() > 0.5 * p.N_limit


@cases
def test_stuck_position_sensor(case):
    p = CASES[case]()
    r = Run(case, "EEG", 18, commands=pc_state([(0, 1)], 18), stuck=[(0.6, 18)], no_object=[(0, 18)])
    assert r.mode[-1] == "SENSOR-FAULT"
    assert (r.s.max(axis=0) < 0.8 * p.stroke).all()
    assert np.abs(r.volt[-1]).max() == 0


@cases
def test_pc_stops_sending(case):
    c = pc_state([(0, 1)], 10)
    r = Run(case, "EEG", 18, commands=c)
    assert r.force[-1].max() == 0


# ------------------------------------------------------------------------------------------------ EMG
@cases
def test_emg_contraction_closes_and_relaxing_opens(case):
    p = CASES[case]()
    mV, cal = contraction(lambda t: 0.8 if 2 <= t < 14 else 0.0, 20)
    r = Run(case, "EMG", 20, emg=mV, args=cal)
    assert r.force[(r.t > 11) & (r.t < 14)][:, list(p.main)].min() > 0.4 * p.N_limit
    assert r.force.max() < 1.15 * p.N_limit
    assert r.force[-1].max() == 0


@cases
def test_emg_twitch_is_ignored_and_electrode_off_opens(case):
    mV, cal = contraction(lambda t: 0.5 if 2 <= t < 2.12 else 0.7 if t > 4 else 0.0, 16)
    mV = [3300 if t >= 12 else x for t, x in zip(np.arange(0, 16, 0.01), mV)]
    r = Run(case, "EMG", 16, emg=mV, args=cal)
    assert r.s[r.t < 4].max() <= r.s[0].max() + 2.2
    assert r.mode[-1] == "SIGNAL-LOST"
    assert r.force[-1].max() == 0


# ------------------------------------------------------------------------------------------------ calibration of a new board
@cases
def test_new_board_keeps_the_motors_off_until_it_is_calibrated(case):
    p = CASES[case]()
    n = len(p.stroke)
    commands = {300: "cal open"}
    k = 400
    for i in range(n):                                             # drive every actuator to its end stop
        for _ in range(int(np.ceil(p.stroke[i] / p.v0 * 2)) + 3):
            commands[k] = f"jog {i + 1} 6 1000"
            k += 2
    commands[k + 10] = "cal close"
    commands[k + 30] = "cal emg"
    r = Run(case, "EMG", (k + 1200) / 100, commands=commands, args=("new",), no_object=[(0, 1e6)])
    assert set(r.mode[:300]) == {"NOT-CALIBRATED"} and np.abs(r.volt[:300]).max() == 0
    assert "failed" not in r.serial and "repeat" not in r.serial
    assert r.mode[-1] == "OPEN"
    assert np.allclose(r.s[-1], p.s_open, atol=0.3)


# ------------------------------------------------------------------------------------------------ board without sensors
@cases
def test_board_without_sensors_sends_the_test_signal_and_keeps_the_motors_off(case):
    r = Run(case, "EMG", 20, args=("new",))
    assert f"#ID,ESP32,{case},EMG,2.1,TEST" in r.serial
    u = [float(q.split(",")[2]) for q in r.serial.splitlines() if q.startswith("#E,")]
    assert len(u) > 900 and max(u) > 0.7 and min(u) == 0
    assert np.abs(r.volt).max() == 0


@cases
def test_calibrated_hand_does_not_follow_the_test_signal(case):
    r = Run(case, "EEG", 24, commands={0: "test on"})
    states = {int(q.split(",")[3]) for q in r.serial.splitlines() if q.startswith("#S")}
    assert {0, 1} <= states                                        # the board itself recognises both states of its test signal
    assert set(r.mode[5:]) == {"TEST-SIGNAL"} and np.abs(r.volt[5:]).max() == 0


# ------------------------------------------------------------------------------------------------ settings sent by the application
@cases
def test_speed_and_force_settings(case):
    p = CASES[case]()
    plan = pc_state([(0, 0), (2, 1)], 26)
    normal = Run(case, "EEG", 26, commands=plan)
    half = Run(case, "EEG", 26, commands={**plan, 10: "set speed 50", 20: "set force 50"})
    first = lambda r: r.t[np.argmax(r.force.max(axis=1) > 0)]                      # noqa: E731  time of the first touch
    assert first(half) - 2 > 1.5 * (first(normal) - 2)
    assert half.force.max() < 0.6 * p.N_limit < normal.force.max()


@cases
def test_emg_settings_and_calibration_of_the_user(case):
    """A weak contraction (15 %) only closes the hand after the application has sent a lower threshold."""
    mV, cal = contraction(lambda t: 0.17 if t > 4 else 0.0, 16)
    assert Run(case, "EMG", 16, emg=mV, args=cal).force.max() == 0
    assert Run(case, "EMG", 16, emg=mV, args=cal, commands={50: "set emg 8 4 200"}).force.max() > 0
    assert Run(case, "EMG", 16, emg=mV, args=cal, commands={50: f"set cal {cal[0]:.0f} {cal[0] + 0.4 * (cal[1] - cal[0]):.0f}"}).force.max() > 0
