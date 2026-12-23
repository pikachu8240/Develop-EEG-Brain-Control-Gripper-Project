"""Case 1, hand exoskeleton driven by EMG - OpenSim analysis (single file).

The user contracts the weak finger flexors: the muscle gives the signal AND a small part of the grip force, the exoskeleton adds the rest.
Input: input_closed_loop.csv and input_emg_command.csv, MATLAB results of Case1_Hand_Exoskeleton/EMG (SIMULATED EMG).
Question: how much of the grip comes from the muscle and how much from the exoskeleton?
Method: prescribed motion + static muscle-tendon equilibrium. Everything in this file is simulation.
Run: pip install opensim matplotlib ; python case1_opensim_emg.py
"""
import csv
from pathlib import Path
import numpy as np
import opensim as osim
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
BLUE, TEAL, ORANGE, PURPLE, RED, GREY = "#2563eb", "#0d9488", "#e07a1f", "#7c3aed", "#dc2626", "#6b7280"
plt.rcParams.update({"font.size": 11, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200, "savefig.bbox": "tight"})


def read_csv(name):
    """MATLAB result file -> dictionary of columns"""
    with open(HERE / name) as f:
        rows = list(csv.reader(f))
    a = np.array([[float(x) for x in r] for r in rows[1:]])
    return {k: a[:, i] for i, k in enumerate(rows[0])}


def write_mot(name, time, cols):
    """motion file for the OpenSim GUI (File > Load Motion), angles in radians"""
    with open(OUT / name, "w") as f:
        f.write(f"{name}\nversion=1\nnRows={len(time)}\nnColumns={len(cols) + 1}\ninDegrees=no\nendheader\ntime\t" + "\t".join(cols) + "\n")
        for i, t in enumerate(time):
            f.write(f"{t:.4f}\t" + "\t".join(f"{v[i]:.6f}" for v in cols.values()) + "\n")


def write_table(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows([[f"{x:.5g}" for x in r] for r in rows])


def report(lines):
    (OUT / "results.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


# ---------------------------------------------------------------- hand model (hand_forearm.osim: 12 muscles, 16 joints)
FINGERS = ("idx", "mid", "rng", "lit")
SHARE = np.array([90, 100, 70]) / 260            # MCP : PIP : DIP share of the total finger flexion
TRAVEL = {"index + little": 50.0, "middle + ring": 60.0, "thumb": 40.0}      # HERO actuator strokes [mm]
F_MAX, BOWDEN = 81.9, float(np.exp(-0.150 * np.pi))      # HERO: actuator force at 12 V [N], cable efficiency
LEVER = 0.011                                    # cable lever at the finger [m] (50 mm of travel for 260 deg)
L_TIP = 0.060                                    # MCP to contact point [m]

model = osim.Model(str(HERE / "hand_forearm.osim"))
state = model.initSystem()
coords = model.updCoordinateSet()
muscles = {model.getMuscles().get(i).getName(): model.updMuscles().get(i) for i in range(model.getMuscles().getSize())}


def pose(frac, thumb=None, wrist=-0.35):
    """finger flexion for a cable travel given as a fraction of the stroke"""
    q = {"wrist_flex": wrist}
    for f in FINGERS:
        for j, s in zip(("MCP", "PIP", "DIP"), SHARE):
            q[f"{f}_{j}_flex"] = np.radians(260) * frac * s
    k = frac if thumb is None else thumb
    q.update(thb_CMC_flex=np.radians(20) * k, thb_MCP_flex=np.radians(30) * k, thb_IP_flex=np.radians(40) * k)
    return q


def set_pose(q):
    for k, v in q.items():
        c = coords.get(k)
        c.setValue(state, float(np.clip(v, c.getRangeMin(), c.getRangeMax())), False)


def muscle_state(act):
    """static equilibrium of every muscle-tendon unit for the given activations -> force [N], normalised fibre length, moment arms"""
    for n, m in muscles.items():
        m.setActivation(state, max(0.01, act.get(n, 0.01)))
    model.realizeVelocity(state)
    model.equilibrateMuscles(state)
    model.realizeDynamics(state)
    return {n: (m.getTendonForce(state), m.getNormalizedFiberLength(state)) for n, m in muscles.items()}


def mcp_torque(res, finger):
    """net flexion torque of the muscles about the MCP joint [N m]"""
    c = coords.get(f"{finger}_MCP_flex")
    return sum(res[n][0] * muscles[n].computeMomentArm(state, c) for n in (f"FDP_{finger}", f"EDC_{finger}"))


def draw_hand(ax, q, act, title, cup=False, forces=None):
    set_pose(q)
    model.realizePosition(state)
    p = lambda b, x=0.0: np.array([model.getBodySet().get(b).findStationLocationInGround(state, osim.Vec3(x, 0, 0)).get(k) for k in (0, 1)])
    ax.plot(*np.array([p("fore", -0.17), p("fore", 0)]).T, color="#ecd3c2", lw=44, solid_capstyle="round", zorder=1)
    ends = {"idx": .022, "mid": .023, "rng": .023, "lit": .019}
    ax.plot(*np.array([p("palm", -0.066), p("palm", -0.012)]).T, color="#e2b99f", lw=34, solid_capstyle="round", zorder=2)
    for f, col in zip(("lit", "rng", "mid", "idx"), ("#d9a27f", "#d9a27f", "#dca684", "#e3b08f")):
        a = np.array([p(f"{f}_prox"), p(f"{f}_mid"), p(f"{f}_dist"), p(f"{f}_dist", ends[f])])
        ax.plot(*a.T, color="#8b5a3c", lw=15, solid_capstyle="round", solid_joinstyle="round", zorder=3)
        ax.plot(*a.T, color=col, lw=12.5, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    a = np.array([p("thb_meta"), p("thb_prox"), p("thb_dist"), p("thb_dist", .025)])
    ax.plot(*a.T, color="#8b5a3c", lw=17, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    ax.plot(*a.T, color="#e3b08f", lw=14.5, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    for n, m in muscles.items():
        path = m.getGeometryPath().getCurrentPath(state)
        s = np.array([[path.get(i).getLocationInGround(state).get(k) for k in (0, 1)] for i in range(path.getSize())])
        a = act.get(n, 0.01)
        ax.plot(*s.T, color=plt.cm.YlOrRd(0.25 + 0.75 * a) if a > 0.03 else "#9aa3b2", lw=1.2 + 2.5 * a, zorder=5)
    # exoskeleton cable on the back of the index finger
    b = [model.getBodySet().get(f"idx_{k}") for k in ("prox", "mid", "dist")]
    s = [model.getBodySet().get("fore").findStationLocationInGround(state, osim.Vec3(-0.10, 0.034, 0)), model.getBodySet().get("palm").findStationLocationInGround(state, osim.Vec3(-0.045, 0.021, 0))]
    s += [x.findStationLocationInGround(state, osim.Vec3(0.012, 0.0115, 0)) for x in b]
    s = np.array([[v.get(0), v.get(1)] for v in s])
    ax.plot(*s.T, color="#111827", lw=2.4, zorder=6)
    ax.plot(*s[1:].T, "s", color="white", mec="#111827", ms=6, zorder=7)
    if cup:
        c = np.array(CUP)
        ax.add_patch(plt.Circle(c, CUP_R, color="#cbd5e1", ec="#475569", lw=1.5, zorder=2.5))
    ax.set_aspect("equal")
    ax.set(xlim=(-0.17, 0.115), ylim=(-0.155, 0.075))
    ax.axis("off")
    ax.set_title(title, fontsize=12)


CUP, CUP_R = (0.0, 0.0), 0.022


def place_cup():
    """cup centre between the curled fingers and the thumb at first contact (55 % travel)"""
    global CUP
    set_pose(pose(0.55))
    model.realizePosition(state)
    g = lambda b, x: np.array([model.getBodySet().get(b).findStationLocationInGround(state, osim.Vec3(x, 0, 0)).get(k) for k in (0, 1)])
    pts = [g("idx_prox", .02), g("idx_mid", .012), g("idx_dist", .012)]
    A = np.array([[2 * (p[0] - pts[0][0]), 2 * (p[1] - pts[0][1])] for p in pts[1:]])
    CUP = tuple(np.linalg.solve(A, [p @ p - pts[0] @ pts[0] for p in pts[1:]]))
    return float(np.hypot(*(pts[0] - np.array(CUP)))) - 0.0095


STRENGTH = 0.20            # remaining strength of the weak hand, fraction of the healthy maximum force (assumption)
CUP_R = place_cup()
FLEX = [n for n in muscles if n.startswith("FDP")] + ["FPL"]
healthy = {n: muscles[n].getMaxIsometricForce() for n in muscles}


def fingertip(act, strength, x):
    """active fingertip force of the index finger [N]: torque with activation minus the passive torque, over the finger length"""
    global state
    for n in FLEX:
        muscles[n].setMaxIsometricForce(healthy[n] * strength)
    state = model.initSystem()
    set_pose(pose(x))
    q = [mcp_torque(muscle_state({n: a for n in FLEX}), "idx") for a in (0.01, act)]
    return max(q[1] - q[0], 0) / L_TIP


# ---------------------------------------------------------------- 1. strength of the hand at the cup
A = np.linspace(0.01, 1, 14)
strong = np.array([fingertip(a, 1.0, 0.6) for a in A])
weak = np.array([fingertip(a, STRENGTH, 0.6) for a in A])
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.8))
ax[0].plot(100 * A, strong, color=TEAL, lw=2.4, label="healthy hand")
ax[0].plot(100 * A, weak, color=ORANGE, lw=2.4, label=f"weak hand ({100 * STRENGTH:.0f} % strength)")
ax[0].plot(100 * A, np.maximum(weak, 3.0 * (A > 0.2)), color=BLUE, lw=2.4, label="weak hand + exoskeleton")
ax[0].axvline(20, color=GREY, ls=":", label="EMG threshold")
ax[0].set(xlabel="flexor activation [%]", ylabel="index fingertip force [N]", title="Grip force from the same effort")
ax[0].legend(fontsize=10)
xs = np.linspace(0, 0.85, 12)
for s, c, n in ((1.0, TEAL, "healthy"), (STRENGTH, ORANGE, "weak")):
    ax[1].plot(260 * xs, [fingertip(1.0, s, x) for x in xs], color=c, lw=2.4, label=f"{n}, full effort")
ax[1].axhline(3.0, color=BLUE, ls="--", label="exoskeleton force limit")
ax[1].axvline(143, color=GREY, ls=":", label="contact with the cup")
ax[1].set(xlabel="total finger flexion [deg]", ylabel="index fingertip force [N]", title="Effect of the finger posture")
ax[1].legend(fontsize=10)
fig.tight_layout()
fig.savefig(OUT / "01_strength.png")

# ---------------------------------------------------------------- 2. session
d, e = read_csv("input_closed_loop.csv"), read_csv("input_emg_command.csv")
t = d["time_s"]
act = np.interp(t, e["time_s"], e["activation"])
x = d["pos_index+little"] / 50.0
total = d["force_index+little"]
gx, ga = np.linspace(0, 0.85, 8), np.linspace(0.01, 1, 6)
table = np.array([[fingertip(a, STRENGTH, u) for a in ga] for u in gx])
muscle = np.array([np.interp(max(a, .01), ga, [np.interp(u, gx, table[:, j]) for j in range(len(ga))]) for u, a in zip(x, act)])
touch = total > 0.05
m = np.where(touch, np.minimum(muscle, total), 0)
exo = total - m
cols = {"wrist_flex": np.full(len(t), -0.35)}
fr = {"idx": x, "lit": x, "mid": d["pos_middle+ring"] / 60.0, "rng": d["pos_middle+ring"] / 60.0}
for f, v in fr.items():
    for j, s in zip(("MCP", "PIP", "DIP"), SHARE):
        cols[f"{f}_{j}_flex"] = np.radians(260) * v * s
for j, deg in (("CMC", 20), ("MCP", 30), ("IP", 40)):
    cols[f"thb_{j}_flex"] = np.radians(deg) * d["pos_thumb"] / 40.0
write_mot("case1_emg_motion.mot", t, cols)
fig, ax = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True)
ax[0].plot(e["time_s"], e["activation"], color=TEAL, lw=2, label="flexor activation")
ax[0].plot(e["time_s"], e["normalised"], color=ORANGE, lw=1.2, label="EMG envelope")
ax[0].plot(e["time_s"], e["grasp"], color="k", lw=1.2, ls="--", label="close command")
ax[0].set(ylabel="0..1", title="Case 1 with EMG: muscle and exoskeleton share the grip (simulated EMG)")
ax[1].plot(t, 260 * x, color=BLUE, lw=2, label="index flexion")
ax[1].set(ylabel="total flexion [deg]")
ax[2].stackplot(t, m, exo, colors=[ORANGE, BLUE], alpha=0.75, labels=["weak muscle", "exoskeleton"])
ax[2].set(ylabel="index fingertip force [N]", xlabel="time [s]")
for a in ax:
    a.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
fig.savefig(OUT / "02_session_emg.png")

fig, ax = plt.subplots(1, 4, figsize=(20, 4.9), gridspec_kw={'wspace': 0.03})
for a, u, k, n in zip(ax, (0.0, 0.3, 0.55, 0.0), (0.01, 0.5, 0.6, 0.01), ("Rest: hand open", "Contraction detected", "Cup held", "Muscle relaxed: open")):
    draw_hand(a, pose(u), {q: k for q in FLEX}, n, cup=True)
fig.suptitle("Case 1 with EMG: the flexor muscles are active (orange) and the exoskeleton cable (black) adds force", fontweight="bold")
fig.savefig(OUT / "03_hand_poses.png")

hold = touch & (e["grasp"][np.clip(np.searchsorted(e["time_s"], t), 0, len(e["time_s"]) - 1)] > 0) & (total > 1.0)
share = 100 * m[hold].sum() / total[hold].sum()
write_table("force_sharing.csv", ["time_s", "activation", "index_flexion_deg", "muscle_force_N", "exoskeleton_force_N"], np.column_stack([t, act, 260 * x, m, exo]))
report(["CASE 1 HAND EXOSKELETON - EMG - OPENSIM " + osim.GetVersion(),
        f"Index fingertip force at full effort, finger on the cup: healthy {strong[-1]:.1f} N, weak hand {weak[-1]:.1f} N",
        f"Weak hand at the EMG threshold (20 % activation): {np.interp(.2, A, weak):.2f} N alone, up to 3.0 N with the exoskeleton",
        f"During holding the muscle gives {share:.0f} % of the fingertip force and the exoskeleton {100 - share:.0f} %",
        f"Assumed remaining strength: {100 * STRENGTH:.0f} % of a healthy hand",
        "Everything in this folder is simulated (EMG, exoskeleton, hand and muscles; simplified planar model)."])
