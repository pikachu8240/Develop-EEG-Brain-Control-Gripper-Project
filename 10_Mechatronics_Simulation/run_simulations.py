#!/usr/bin/env python3
"""Closed-loop simulations and safety checks of both devices with the code of the application (08_GUI/software/eegbio).

    python run_simulations.py

Writes  10_Mechatronics_Simulation/case*_closed_loop_*.csv, safety_checks.csv
        11_Results/02_Control/*.png, 11_Results/03_Safety/*.png
EEG runs use the real recording 182556. EMG, actuators, hands and contact are simulated.
"""
import copy
import csv
import sys
from pathlib import Path
from types import SimpleNamespace

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "08_GUI" / "software"))

from eegbio.actuator import HandPlant                                      # noqa: E402
from eegbio.config import FOCUSED, MODEL_PATH, RAW_DIR, RELAXED, SLEEPY    # noqa: E402
from eegbio.controller import HandController, Command                      # noqa: E402
from eegbio.hands import CASES                                             # noqa: E402
from eegbio.io import load_recording                                       # noqa: E402
from eegbio.simulation import DT, simulate, step_metrics                   # noqa: E402
from eegbio.states import StateEstimator, load_bundle                      # noqa: E402

BLUE, TEAL, ORANGE, PURPLE, RED, GREEN, GREY, INK = "#2563eb", "#0d9488", "#d97706", "#7c3aed", "#dc2626", "#16a34a", "#64748b", "#111827"
LINES = [BLUE, TEAL, ORANGE, PURPLE, RED]
TITLE = {1: "Case 1, hand exoskeleton", 2: "Case 2, prosthetic hand"}
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100})


def folder(name):
    d = ROOT / "11_Results" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(fig, path):
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path.relative_to(ROOT))


def schedule(steps, t_end, stop=None, lost=None):
    """One EEG decision per second from [(start time, state), ...]."""
    out = []
    for t in np.arange(0.0, t_end, 1.0):
        if stop is not None and t > stop:
            break
        state = [s for a, s in steps if a <= t][-1]
        out.append(SimpleNamespace(t=float(t), state=state, signal_lost=lost is not None and lost[0] <= t < lost[1]))
    return out


def recorded_decisions(name="eeg_20261202_182556"):
    rec = load_recording(RAW_DIR / f"{name}.csv")
    est = StateEstimator(rec.fs, load_bundle(MODEL_PATH))
    return rec, est.push(rec.volts)


# ---------------------------------------------------------------------------------------------- closed-loop logs
def session_effort(t):
    """Three contractions and one short twitch."""
    return 0.40 if 4 <= t < 11 else 0.50 if 15 <= t < 15.12 else 0.65 if 19 <= t < 27 else 0.95 if 31 <= t < 36 else 0.0


def write_log(path, p, r):
    head = ["time_s"] + [f"{p.travel_name.replace(' ', '_')}_{a.replace(' ', '')}_mm" for a in p.actuators] + [f"force_{a.replace(' ', '')}_N" for a in p.actuators]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(head + ["closure_percent", "emg_command", "mode"])
        for k in range(0, len(r["t"]), 5):
            w.writerow([f"{r['t'][k]:.2f}"] + [f"{x:.3f}" for x in (*r["s"][k], *r["tip_force"][k], r["closure"][k], r["u"][k])] + [r["mode"][k]])
    print("wrote", path.relative_to(ROOT))


# ---------------------------------------------------------------------------------------------- control figures
def block_diagram(path):
    fig, ax = plt.subplots(figsize=(13, 5.2))
    ax.set(xlim=(0, 130), ylim=(0, 52))
    ax.axis("off")

    def box(x, y, w, h, text, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.2", fc=color + "18", ec=color, lw=1.8))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=10.5, color=INK)

    def arrow(a, b, text="", dy=1.6):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.5))
        if text:
            ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, text, ha="center", fontsize=9, color=GREY)
    box(1, 37, 19, 10, "EEG circuit\n(real hardware)", BLUE)
    box(27, 37, 21, 10, "13 features,\nstate classifier", BLUE)
    box(1, 20, 19, 10, "EMG sensor\n(simulated)", ORANGE)
    box(27, 20, 21, 10, "calibration,\nhysteresis", ORANGE)
    box(56, 26, 19, 15, "Supervisor\nfusion, watchdog,\nE-STOP, lost signal", RED)
    box(83, 26, 19, 15, "PID per actuator\nforce limit\nper finger", PURPLE)
    box(110, 26, 19, 15, "Actuators,\nhand and\nobject", TEAL)
    arrow((20.6, 42), (26.4, 42))
    arrow((20.6, 25), (26.4, 25))
    arrow((48.6, 42), (55.4, 37), "state", 2.6)
    arrow((48.6, 25), (55.4, 30))
    ax.text(54.2, 22.6, "command", ha="center", fontsize=9, color=GREY)
    arrow((75.6, 33.5), (82.4, 33.5))
    arrow((102.6, 33.5), (109.4, 33.5), "voltage")
    ax.plot([119.5, 119.5, 92.5], [25.4, 12, 12], color=INK, lw=1.5)
    arrow((92.5, 12), (92.5, 25.4))
    ax.text(106, 8.6, "position and fingertip force", ha="center", fontsize=9, color=GREY)
    ax.text(65, 3, "Control period 5 ms. EEG decision every 1 s, EMG envelope every 10 ms.", ha="center", fontsize=10, color=GREY)
    ax.set_title("Control structure of both devices", fontsize=14, weight="bold")
    save(fig, path)


def step(p, kp=1.0, ki=1.0, kd=1.0, frac=0.8, T=8.0):
    """Closing without an object: the reference ramp of the controller and the answer of the main actuator."""
    q = copy.deepcopy(p)
    q.s_closed = p.s_open + frac * (p.s_closed - p.s_open)
    plant, ctrl = HandPlant(q, object_present=False), HandController(q, DT)
    ctrl.pid.kp, ctrl.pid.ki, ctrl.pid.kd = p.kp * kp, p.ki * ki, p.kd * kd
    t, y, r = [], [], []
    for k in range(int(T / DT)):
        V = ctrl.update(Command(True, 1.0, "GRASP"), plant.measure(), plant.tip_force)
        plant.advance(V, DT)
        i = p.main[1]
        t.append((k + 1) * DT), y.append(plant.s[i]), r.append(ctrl.ref[i])
    return np.array(t), np.array(y), np.array(r), float(q.s_closed[p.main[1]]), float(p.s_open[p.main[1]])


def control_figures():
    d = folder("02_Control")
    block_diagram(d / "01_block_diagram.png")
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    for a, c in zip(ax, CASES):
        p = CASES[c]()
        t, y, r, goal, y0 = step(p)
        m = step_metrics(t, y, goal, y0)
        a.plot(t, r, "--", color=GREY, label="reference")
        a.plot(t, y, color=TEAL if c == 1 else PURPLE, lw=2.2, label="position")
        a.axhline(goal, color=INK, ls=":", lw=1)
        a.set(xlabel="time [s]", ylabel=f"{p.travel_name}, {p.actuators[p.main[1]]} [mm]", title=TITLE[c], xlim=(0, 8 if c == 1 else 2.5))
        a.legend(loc="lower right")
        a.text(0.97, 0.62, f"rise time {m['rise_time_s']:.2f} s\novershoot {m['overshoot_pct']:.1f} %\nfinal error {m['steady_state_error']:.3f} mm", transform=a.transAxes, va="top", ha="right", bbox=dict(fc="white", ec="#cbd5e1"))
    fig.suptitle("Closing without an object: the actuators follow the reference ramp", fontsize=14, weight="bold")
    fig.tight_layout()
    save(fig, d / "02_step_response.png")

    scale = [0.25, 0.5, 1.0, 1.5, 2.0]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    dec = schedule([(0, FOCUSED)], 14)
    for c, col in ((1, TEAL), (2, PURPLE)):
        err, peak = [], []
        for k in scale:
            p = CASES[c]()
            t, y, r, goal, y0 = step(p, k, k, k)
            err.append(np.sqrt(np.mean((r - y) ** 2)) / (goal - y0) * 100)
            p.kp, p.ki, p.kd = p.kp * k, p.ki * k, p.kd * k
            peak.append(simulate(p, 14, dec)["tip_force"].max() / p.N_limit * 100)
        ax[0].plot(scale, err, "o-", color=col, lw=2, label=TITLE[c])
        ax[1].plot(scale, peak, "o-", color=col, lw=2, label=TITLE[c])
    ax[0].set(xlabel="all PID gains multiplied by", ylabel="tracking error [% of travel, RMS]", ylim=(0, None))
    ax[1].axhline(100, color=RED, ls="--", lw=1.4)
    ax[1].text(2.0, 92, "force limit", color=RED, ha="right", va="top")
    ax[1].set(xlabel="all PID gains multiplied by", ylabel="peak fingertip force [% of limit]", ylim=(0, 140))
    ax[0].legend()
    fig.suptitle("Robustness to the PID gains", fontsize=14, weight="bold")
    fig.tight_layout()
    save(fig, d / "03_gain_robustness.png")


# ---------------------------------------------------------------------------------------------- safety
def safety_checks(p):
    """List of (check, criterion, measured value, passed)."""
    out = []
    main = list(p.main)
    F0 = schedule([(0, FOCUSED)], 20)

    def add(name, criterion, value, ok):
        out.append((name, criterion, value, bool(ok)))

    def released(r, t0):
        k = np.where((r["t"] >= t0) & (r["tip_force"].max(axis=1) <= 1e-6))[0]
        return r["t"][k[0]] - t0 if k.size else np.inf
    r = simulate(p, 20, F0, estop=[(12, 20)])
    add("E-STOP while holding", "force is zero in < 2 s", f"{released(r, 12):.2f} s", released(r, 12) < 2.0)
    half = 0.5 * float(((p.s_contact - p.s_open) / p.v_ref).min())          # half-way to the first contact
    r = simulate(p, 8, F0, estop=[(half, 8)])
    add("E-STOP while closing", "stops before contact, opens", f"peak closure {r['closure'].max():.0f} %", r["tip_force"].max() == 0 and r["closure"][-1] < 3)
    r = simulate(p, 20, F0, estop=[(12, 14)])
    add("Grasp after E-STOP is released", "works again", f"{r['grip'][-1]:.1f} N", r["grip"][-1] > 0.3 * p.N_limit or r["closure"][-1] > 50)
    r = simulate(p, 20, schedule([(0, FOCUSED)], 20, stop=10))
    fired = r["t"][r["mode"] == "WATCHDOG"]
    add("EEG data stop", f"open after {p.watchdog_s:.1f} s", f"{fired[0] - 10:.2f} s", abs(fired[0] - 10 - p.watchdog_s) < 0.1 and r["grip"][-1] == 0)
    r = simulate(p, 20, schedule([(0, FOCUSED)], 20, lost=(12, 20)))
    add("EEG electrode off", "hand opens", f"{released(r, 12):.2f} s", r["grip"][-1] == 0)
    r = simulate(p, 20, schedule([(0, FOCUSED), (12, SLEEPY)], 20))
    add("User becomes drowsy", "hand opens", f"{released(r, 12):.2f} s", r["grip"][-1] == 0)
    r = simulate(p, 20, effort=lambda t: 0.6, source="EMG", emg_lost=[(12, 20)])
    add("EMG electrode off", "hand opens", f"{released(r, 12):.2f} s", r["grip"][-1] == 0)
    r = simulate(p, 20, effort=lambda t: 0.6, source="EMG", emg_cut=[(12, 20)])
    add("EMG cable cut", f"open after {p.watchdog_s:.1f} s", f"{r['t'][r['mode'] == 'WATCHDOG'][0] - 12:.2f} s", r["grip"][-1] == 0)
    r = simulate(p, 60, effort=lambda t: 0.0, source="EMG")
    add("Muscle at rest for 60 s", "hand never closes", f"closure {r['closure'].max():.1f} %", r["closure"].max() < 1)
    r = simulate(p, 6, effort=lambda t: 0.5 if 2 <= t < 2.12 else 0.0, source="EMG")
    add("Muscle twitch of 0.12 s", "hand never closes", f"closure {r['closure'].max():.1f} %", r["closure"].max() < 1)
    r = simulate(p, 20, effort=lambda t: 1.0, source="EMG")
    peak = r["tip_force"].max()
    add("Maximum contraction for 20 s", f"peak force < {1.15 * p.N_limit:.2f} N", f"{peak:.2f} N", peak < 1.15 * p.N_limit)
    r = simulate(p, 15, F0, object_present=False)
    add("Closing without an object", "travel inside the stroke", f"{(r['s'].max(axis=0) / p.stroke).max() * 100:.0f} %", (r["s"].max(axis=0) < p.stroke).all())
    stiff = copy.deepcopy(p)
    stiff.extra["kc"] = 5 * p.extra["kc"]
    peak = simulate(stiff, 20, F0)["tip_force"].max()
    add("Object five times stiffer", f"peak force < {1.5 * p.N_limit:.2f} N", f"{peak:.2f} N", peak < 1.5 * p.N_limit)
    r = simulate(p, 30, schedule([(0, RELAXED), (6, FOCUSED), (26, RELAXED)], 30), effort=lambda t: 0.6 if 4 <= t < 12 else 0.02, source="EEG+EMG")
    hold = r["t"][r["grip"] > 0.2]
    add("Tired muscle, EEG + EMG", "grasp kept until Relaxed", f"{hold[0]:.1f} to {hold[-1]:.1f} s", hold[-1] > 26 and r["grip"][-1] == 0)
    r = simulate(p, 20, F0)
    add("Actuator force", "below the stall force", f"{r['rod_force'].max():.1f} N of {p.F0[0]:.1f} N", (r["rod_force"].max(axis=0) < p.F0).all())

    def faulty(**values):
        def set_fault(sim):
            for name, v in values.items():
                setattr(sim, name, v)
        return set_fault
    peak = simulate(p, 20, F0, fault=faulty(force_gain=0.8))["tip_force"].max()
    add("Force sensor reads 20 % low", f"peak force < {1.5 * p.N_limit:.2f} N", f"{peak:.2f} N", peak < 1.5 * p.N_limit)
    peak = simulate(p, 20, F0, fault=faulty(force_delay=10))["tip_force"].max()
    add("Force signal 50 ms late", f"peak force < {1.15 * p.N_limit:.2f} N", f"{peak:.2f} N", peak < 1.15 * p.N_limit)

    def wire_breaks(sim):
        sim.force_gain = float("nan") if sim.t >= 12 else 1.0
    r = simulate(p, 20, F0, fault=wire_breaks)
    add("Force sensor wire breaks", "hand opens", f"{released(r, 12):.2f} s", r["mode"][-1] == "SENSOR-FAULT" and r["grip"][-1] == 0)

    def pot_sticks(sim):
        sim.position_stuck = sim.t >= half
    r = simulate(p, 20, F0, object_present=False, fault=pot_sticks)
    fired = r["t"][r["mode"] == "SENSOR-FAULT"]
    add("Position sensor sticks", "found in < 1 s, hand opens", f"{fired[0] - half:.2f} s", fired[0] - half < 1 and r["closure"][-1] < 3)
    r = simulate(p, 20, F0, fault=faulty(supply=0.8))
    add("Battery at 9.6 V", "still holds the object", f"{r['grip'][-1]:.1f} N", 0.6 * p.N_limit < r["grip"][-1] and r["tip_force"].max() < 1.15 * p.N_limit)

    def object_taken(sim):
        sim.plant.object_present = sim.t < 12
    r = simulate(p, 20, F0, fault=object_taken)
    add("Object is taken away", "travel inside the stroke", f"{(r['s'].max(axis=0) / p.stroke).max() * 100:.0f} %", (r["s"].max(axis=0) < p.stroke).all())

    def restart(sim):
        if abs(sim.t - 12) < DT / 2:
            sim.ctrl.reset()
    r = simulate(p, 20, F0, fault=restart)
    after = r["tip_force"][r["t"] > 12].max()
    add("Controller restarts while holding", "no jump of the force", f"{after:.2f} N", after < 1.05 * p.N_limit)
    return out


def safety_figures():
    d = folder("03_Safety")
    rows = {c: safety_checks(CASES[c]()) for c in CASES}
    with open(HERE / "safety_checks.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case", "check", "criterion", "measured", "result"])
        for c, rr in rows.items():
            w.writerows([c, *x[:3], "PASS" if x[3] else "FAIL"] for x in rr)
    n = len(rows[1])
    fig, ax = plt.subplots(figsize=(13, 0.42 * n + 1.6))
    ax.axis("off")
    ax.set(xlim=(0, 130), ylim=(-0.4, n + 1.2))
    X = (1, 34, 66, 88, 98, 120)
    for x, h in zip(X, ("Check", "Criterion", "Case 1", "", "Case 2", "")):
        ax.text(x, n + 0.45, h, weight="bold", fontsize=11.5, va="center")
    for i, (a, b) in enumerate(zip(rows[1], rows[2])):
        y = n - 0.55 - i
        if i % 2 == 0:
            ax.axhspan(y - 0.5, y + 0.5, color="#f1f5f9", zorder=0)
        for x, s in zip(X, (a[0], a[1] if a[1] == b[1] else f"{a[1]} / {b[1].split('< ')[-1]}".replace(' N /', ' /'), a[2], None, b[2], None)):
            if s:
                ax.text(x, y, s, va="center", fontsize=11)
        for x, ok in ((88, a[3]), (120, b[3])):
            ax.text(x, y, "PASS" if ok else "FAIL", va="center", weight="bold", color=GREEN if ok else RED, fontsize=11)
    ok = sum(x[3] for rr in rows.values() for x in rr)
    ax.set_title(f"Safety checks in simulation: {ok} of {2 * n} passed", fontsize=14, weight="bold")
    save(fig, d / "01_safety_table.png")

    fig, ax = plt.subplots(3, 2, figsize=(13, 8), sharex=True, gridspec_kw=dict(height_ratios=(1.1, 1.1, 0.8)))
    spans = ((12, 15, "E-STOP"), (22, 25, "electrode off"), (34, 41, "cable cut"))
    names = ["init", "OPEN", "GRASP", "GRASP-FORCE-LIMIT", "SIGNAL-LOST", "WATCHDOG", "E-STOP"]
    for j, c in enumerate(CASES):
        p = CASES[c]()
        r = simulate(p, 48, effort=lambda t: 0.7 if t > 2 else 0.0, source="EMG", estop=[spans[0][:2]], emg_lost=[spans[1][:2]], emg_cut=[spans[2][:2]])
        for k, name in enumerate(p.actuators):
            ax[0, j].plot(r["t"], r["s"][:, k], color=LINES[k], label=name)
            ax[1, j].plot(r["t"], r["tip_force"][:, k], color=LINES[k])
        ax[1, j].axhline(p.N_limit, color=RED, ls="--", lw=1.2)
        ax[2, j].step(r["t"], [names.index(m) for m in r["mode"]], color=INK, where="post")
        ax[2, j].set_yticks(range(len(names)), [m.replace("GRASP-FORCE-LIMIT", "force limit").replace("-", " ").lower() for m in names])
        ax[0, j].set_title(TITLE[c], weight="bold")
        ax[0, j].set_ylabel(p.travel_name + " [mm]")
        ax[1, j].set_ylabel("fingertip force [N]")
        ax[2, j].set_xlabel("time [s]")
        ax[0, j].legend(ncol=5, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.0))
        ax[0, j].set_ylim(0, r["s"].max() * 1.35)
        for a in ax[:, j]:
            for t0, t1, text in spans:
                a.axvspan(t0, t1, color=RED, alpha=0.10, lw=0)
        for t0, t1, text in spans:
            ax[1, j].text((t0 + t1) / 2, p.N_limit * 1.12, text, ha="center", fontsize=9, color=RED)
        ax[1, j].set_ylim(0, p.N_limit * 1.3)
    fig.suptitle("The hand opens for every fault while the user keeps contracting (simulated EMG)", fontsize=14, weight="bold")
    fig.tight_layout()
    save(fig, d / "02_safety_scenarios.png")
    return rows


def main():
    rec, dec = recorded_decisions()
    for c in CASES:
        p = CASES[c]()
        write_log(HERE / f"case{c}_closed_loop_eeg.csv", p, simulate(p, rec.duration_s, dec))
        write_log(HERE / f"case{c}_closed_loop_emg.csv", p, simulate(p, 40, effort=session_effort, source="EMG"))
    control_figures()
    rows = safety_figures()
    for c, rr in rows.items():
        for x in rr:
            print(c, *x[:3], "PASS" if x[3] else "FAIL", sep=" | ")


if __name__ == "__main__":
    main()
