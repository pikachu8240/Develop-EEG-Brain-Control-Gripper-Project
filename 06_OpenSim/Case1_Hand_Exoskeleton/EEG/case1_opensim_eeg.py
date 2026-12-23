"""Case 1, hand exoskeleton driven by EEG - OpenSim analysis (single file).

The user does not contract the hand: the EEG state "Focused" closes the exoskeleton and the cables move a passive hand.
Input: input_closed_loop.csv, the MATLAB result of Case1_Hand_Exoskeleton/EEG (cable travel over time from a REAL EEG recording).
Questions: how do the finger muscles stretch, and how much cable force do a relaxed and a stiff (spastic) hand need?
Method: prescribed motion + static muscle-tendon equilibrium (fingers move slowly, inertia is neglected). Simulation, simplified planar hand.
Run: pip install opensim matplotlib ; python case1_opensim_eeg.py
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


# ---------------------------------------------------------------- 1. hand posture against cable travel
CUP_R = place_cup()
grid = np.linspace(0, 0.85, 18)
tones = {"relaxed": 0.01, "tone 5 %": 0.05, "tone 10 %": 0.10, "tone 20 %": 0.20}
closing, opening, fibre = {}, {}, {}
for name, a in tones.items():
    tc, to, lf = [], [], []
    for x in grid:
        set_pose(pose(x))
        r = muscle_state({n: a for n in muscles if n.startswith("EDC")})          # extensor tone resists closing
        tc.append(-sum(mcp_torque(r, f) for f in ("idx", "lit")))
        if a == 0.01:
            lf.append([r["FDP_idx"][1], r["EDC_idx"][1]])
        r = muscle_state({n: a for n in muscles if n.startswith("FDP")})          # flexor tone (typical after a stroke) resists opening
        to.append(sum(mcp_torque(r, f) for f in ("idx", "lit")))
    closing[name] = np.maximum(tc, 0) / LEVER / BOWDEN
    opening[name] = np.maximum(to, 0) / LEVER / BOWDEN
    if lf:
        fibre = np.array(lf)

fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
for (n, _), c in zip(tones.items(), (GREY, TEAL, ORANGE, RED)):
    ax[0].plot(100 * grid, closing[n], color=c, lw=2.2, label=n)
    ax[1].plot(100 * grid, opening[n], color=c, lw=2.2, label=n)
for a, t in zip(ax[:2], ("Closing against the extensor muscles", "Opening against the flexor muscles")):
    a.axhline(F_MAX, color="k", ls="--", lw=1.3, label="HERO actuator limit (12 V)")
    a.set(xlabel="cable travel [% of stroke]", ylabel="actuator force, index + little [N]", title=t)
ax[1].legend(fontsize=9)
ax[2].plot(100 * grid, fibre[:, 0], color=BLUE, lw=2.2, label="flexor (FDP)")
ax[2].plot(100 * grid, fibre[:, 1], color=ORANGE, lw=2.2, label="extensor (EDC)")
ax[2].axhspan(0.5, 1.5, color=TEAL, alpha=0.08, label="working range of the fibre")
ax[2].set(xlabel="cable travel [% of stroke]", ylabel="fibre length / optimal length", title="Index finger muscles, passive hand", ylim=(0.3, 1.8))
ax[2].legend(fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "01_cable_force_and_muscle_length.png")

# ---------------------------------------------------------------- 2. the session driven by the EEG recording
d = read_csv("input_closed_loop.csv")
t = d["time_s"]
frac = {k: d["pos_" + k.replace(" ", "")] / s for k, s in TRAVEL.items()}
F = np.array([frac["index + little"], frac["middle + ring"], frac["middle + ring"], frac["index + little"]])
cols = {"wrist_flex": np.full(len(t), -0.35)}
for f, x in zip(FINGERS, F):
    for j, s in zip(("MCP", "PIP", "DIP"), SHARE):
        cols[f"{f}_{j}_flex"] = np.radians(260) * x * s
for j, deg in (("CMC", 20), ("MCP", 30), ("IP", 40)):
    cols[f"thb_{j}_flex"] = np.radians(deg) * frac["thumb"]
write_mot("case1_eeg_motion.mot", t, cols)
res = [muscle_state({}) for _ in (set_pose({k: v[i] for k, v in cols.items()}) for i in range(0, len(t), 5))]
tt = t[::5]
fig, ax = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True)
for j, c in zip(("MCP", "PIP", "DIP"), (BLUE, TEAL, ORANGE)):
    ax[0].plot(t, np.degrees(cols[f"idx_{j}_flex"]), color=c, lw=2, label=f"index {j}")
ax[0].set(ylabel="flexion [deg]", title="Case 1 with EEG: hand moved by the exoskeleton (real EEG recording, simulated hand)")
ax[1].plot(tt, [r["FDP_idx"][1] for r in res], color=BLUE, lw=2, label="flexor (FDP)")
ax[1].plot(tt, [r["EDC_idx"][1] for r in res], color=ORANGE, lw=2, label="extensor (EDC)")
ax[1].set(ylabel="fibre length / optimal")
ax[2].plot(t, d["force_index+little"], color=BLUE, lw=2, label="index, little")
ax[2].plot(t, d["force_middle+ring"], color=TEAL, lw=2, label="middle, ring")
ax[2].plot(t, d["force_thumb"], color=ORANGE, lw=2, label="thumb")
ax[2].set(ylabel="fingertip force [N]", xlabel="time [s]")
for a in ax:
    a.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
fig.savefig(OUT / "02_session_eeg.png")

fig, ax = plt.subplots(1, 4, figsize=(20, 4.9), gridspec_kw={'wspace': 0.03})
for a, x, n in zip(ax, (0.0, 0.3, 0.55, 0.0), ("Relaxed: hand open", "Focused: cables push", "Focused: cup held", "Sleepy or signal lost: open again")):
    draw_hand(a, pose(x), {}, n, cup=True)
fig.suptitle("Case 1 with EEG: the muscles stay passive (grey), the black exoskeleton cable moves the finger", fontweight="bold")
fig.savefig(OUT / "03_hand_poses.png")

write_table("cable_force.csv", ["travel_percent"] + [f"close_{n}_N" for n in tones] + [f"open_{n}_N" for n in tones], np.column_stack([100 * grid, *closing.values(), *opening.values()]))
worst = max((o.max(), n) for n, o in opening.items())
ok = [n for n in tones if opening[n].max() < F_MAX and closing[n].max() < F_MAX]
report(["CASE 1 HAND EXOSKELETON - EEG - OPENSIM " + osim.GetVersion(),
        f"Relaxed hand: actuator force to close at most {closing['relaxed'].max():.1f} N, to open at most {opening['relaxed'].max():.1f} N (index + little)",
        *[f"Muscle {n}: close {closing[n].max():.1f} N, open {opening[n].max():.1f} N" for n in list(tones)[1:]],
        f"Within the HERO limit of {F_MAX} N: " + ", ".join(ok),
        f"Fibre length during closing: flexor {fibre[:,0].min():.2f}-{fibre[:,0].max():.2f}, extensor {fibre[:,1].min():.2f}-{fibre[:,1].max():.2f} of optimal",
        "Real: the EEG recording behind the motion. Simulated: exoskeleton, hand and muscles (simplified planar model)."])
