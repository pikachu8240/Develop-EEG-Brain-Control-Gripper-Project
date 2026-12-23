"""Case 2, prosthetic hand driven by EEG - OpenSim analysis (single file).

The EEG state opens and closes the hand; the remaining arm muscles have to carry it.
Input: input_closed_loop.csv, the MATLAB result of Case2_Prosthetic_Hand/EEG (rod positions over time from a REAL EEG recording).
Question: how much more must the elbow flexors work with the prosthesis than with a natural forearm and hand?
Method: OpenSim model of the arm with the CAD hand, static optimisation (minimum sum of squared activations) of the elbow torque. Simulation.
Run: pip install opensim matplotlib scipy ; python case2_opensim_eeg.py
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
from scipy.optimize import minimize


# ---------------------------------------------------------------- arm with the prosthetic hand
# CAD axes: +y towards the fingertips, palm towards -z. Elbow axis parallel to x at y = -285 mm, 160 mm of residual forearm.
MM = 1e-3
ELBOW = np.array([36.4, -285.0, 71.6])
STUMP_END = -125.0
R_CAD = np.array([[0, 0, -1.0], [0, -1.0, 0], [-1.0, 0, 0]])       # CAD axes -> ground with the elbow straight (arm hanging, palm forward)
PIN = {"Index": [(-7.6, 66.63, 63.79), (-7.6, 110.76, 54.48), (-7.6, 136.60, 42.88)], "Middle": [(14.4, 73.63, 63.79), (14.4, 117.99, 55.65), (14.4, 144.63, 46.02)],
       "Ring": [(36.4, 66.63, 63.79), (36.4, 107.53, 44.78), (36.4, 122.85, 20.96)], "Little": [(58.4, 59.63, 63.79), (58.4, 91.93, 52.74), (58.4, 108.01, 29.46)]}
LINK = {k: np.array(v, float) for k, v in {
    "Index": [(17.63, 73.79), (63.22, 73.79), (80.55, 68.95), (66.63, 63.79), (66.63, 56.79), (106.61, 58.21), (110.76, 54.48), (99.27, 54.25), (135.89, 48.99), (136.60, 42.88)],
    "Middle": [(24.63, 73.79), (69.98, 73.79), (87.41, 69.32), (73.63, 63.79), (73.63, 56.79), (113.57, 59.05), (117.99, 55.65), (106.51, 55.12), (143.38, 52.05), (144.63, 46.02)],
    "Ring": [(17.63, 73.79), (65.29, 73.79), (81.36, 65.68), (66.63, 63.79), (66.63, 56.79), (106.08, 50.17), (107.53, 44.78), (96.28, 47.14), (126.55, 25.87), (122.85, 20.96)],
    "Little": [(10.63, 73.79), (57.51, 73.79), (74.10, 66.80), (59.63, 63.79), (59.63, 56.79), (90.60, 58.33), (91.93, 52.74), (84.10, 53.60), (112.82, 34.48), (108.01, 29.46)],
    "Thumb": [(-22.17, 71.30), (25.27, 71.30), (41.82, 64.21), (26.83, 61.30), (26.83, 53.30), (67.72, 50.28), (68.21, 43.38)]}.items()}
UT, DT = np.array([-0.462, 0.866, -0.192]), np.array([0.501, 0.433, 0.749])      # thumb: actuator direction and hinge direction
UT /= np.linalg.norm(UT); DT -= DT @ UT * UT; DT /= np.linalg.norm(DT); WT = np.cross(DT, UT)
SWING = (19.7, 0.0, 69.3)                                                        # axis of the thumb servo (parallel to y)
SOCKET = {"Socket": (.45, .50, .60), "Forearm_Shell": (.22, .22, .25), "Palm": (.50, .50, .53)}


def linkage(P, ext):
    """rod extension [mm] -> rotations of proximal, middle and tip relative to the CAD pose [rad]"""
    ang = lambda v: np.arctan2(v[1], v[0])
    rot = lambda a, v: np.array([np.cos(a) * v[0] - np.sin(a) * v[1], np.sin(a) * v[0] + np.cos(a) * v[1]])
    L = lambda i, j: np.hypot(*(P[i] - P[j]))
    def circ(A, ra, B, rb, near):
        d = B - A; D = np.hypot(*d); a = (ra**2 - rb**2 + D**2) / 2 / D; h = np.sqrt(max(ra**2 - a**2, 0)); m = A + a * d / D; n = np.array([-d[1], d[0]]) / D * h
        return min((m + n, m - n), key=lambda q: np.hypot(*(q - near)))
    e0 = P[1][0] - P[0][0] - 42; A, D = P[2], P[5]; G = P[8] if len(P) > 7 else None; out = np.zeros(3)
    for e in np.linspace(e0, ext, max(2, int(abs(ext - e0) / 0.25) + 2)):
        A = circ(P[3], L(2, 3), P[1] + [e - e0, 0], L(1, 2), A); t1 = ang(A - P[3]) - ang(P[2] - P[3]); pip = P[3] + rot(t1, P[6] - P[3])
        D = circ(pip, L(5, 6), P[4], L(4, 5), D); t2 = ang(D - pip) - ang(P[5] - P[6]); new = [t1, t2, 0.0]
        if G is not None:
            dip = pip + rot(t2, P[9] - P[6]); G = circ(dip, L(8, 9), P[3] + rot(t1, P[7] - P[3]), L(7, 8), G); new[2] = ang(G - dip) - ang(P[8] - P[9])
        out = np.array([o + (n - o + np.pi) % (2 * np.pi) - np.pi for o, n in zip(out, new)])
    return out


def frame_rot(z, parent=np.eye(3)):
    """orientation (body-fixed XYZ angles) of a joint frame whose z axis is the hinge axis"""
    z = np.asarray(z, float) / np.linalg.norm(z); x = np.cross([0, 1, 0] if abs(z[1]) < .9 else [1, 0, 0], z); x /= np.linalg.norm(x)
    M = parent @ np.column_stack([x, np.cross(z, x), z]); R = osim.Rotation(osim.Mat33(*M.ravel()))
    return R.convertRotationToBodyFixedXYZ()


def build(prosthesis=True, name="arm"):
    m = osim.Model(); m.setName(name); m.setGravity(osim.Vec3(0, -9.81, 0)); g = m.getGround(); v = lambda a: osim.Vec3(*[float(q) for q in a])
    hum = osim.Body("humerus", 1.9, osim.Vec3(0, 0.15, 0), osim.Inertia(.01, .002, .01)); m.addBody(hum)
    m.addJoint(osim.WeldJoint("shoulder", g, osim.Vec3(0, 1.0, 0), osim.Vec3(0), hum, osim.Vec3(0), osim.Vec3(0)))
    hum.attachGeometry(_cyl(0.011, 0.145, (0, .150, 0), (.93, .90, .82)))
    mass_f, com_f = (0.70, -205.0) if prosthesis else (1.20, -160.0)
    fore = osim.Body("forearm", mass_f, v((np.array([ELBOW[0], com_f, ELBOW[2]]) - ELBOW) * MM), osim.Inertia(.004, .001, .004)); m.addBody(fore)
    j = osim.PinJoint("elbow", hum, osim.Vec3(0), frame_rot((1, 0, 0), R_CAD), fore, osim.Vec3(0), frame_rot((1, 0, 0)))
    c = j.updCoordinate(); c.setName("elbow_flex"); c.setRangeMin(-2.5); c.setRangeMax(0.1); m.addJoint(j)
    for sx in (-9, 9):
        fore.attachGeometry(_cyl(.006, (STUMP_END - 12 - ELBOW[1]) / 2 * MM if prosthesis else .125, (sx * MM, ((STUMP_END - 12 - ELBOW[1]) / 2 * MM if prosthesis else .125), 0), (.93, .90, .82)))
    def add(n, mass, com, parent, pivot, axis, origin, coord, lo=-4.0, hi=4.0):
        b = osim.Body(n, mass, v((np.array(com) - pivot) * MM), osim.Inertia(1e-4, 1e-4, 1e-4)); m.addBody(b)
        if axis is None:
            m.addJoint(osim.WeldJoint(n + "_j", parent, v((np.array(pivot) - origin) * MM), osim.Vec3(0), b, osim.Vec3(0), osim.Vec3(0)))
        else:
            q = osim.PinJoint(n + "_j", parent, v((np.array(pivot) - origin) * MM), frame_rot(axis), b, osim.Vec3(0), frame_rot(axis)); w = q.updCoordinate(); w.setName(coord); w.setRangeMin(lo); w.setRangeMax(hi); m.addJoint(q)
        return b
    def mesh(b, stl, pivot, col):
        f = osim.PhysicalOffsetFrame(stl.lower() + "_frame", b, osim.Transform(v(-np.array(pivot) * MM))); b.addComponent(f); k = osim.Mesh("../Geometry/" + stl + ".stl"); k.set_scale_factors(osim.Vec3(MM)); k.setColor(osim.Vec3(*col)); f.attachGeometry(k)
    if prosthesis:
        O = np.array([36.4, -117.5, 71.6]); base = add("prosthesis", 0.763 - 0.137, (30, -80, 75), fore, O, None, ELBOW, None)
        for s, col in SOCKET.items(): mesh(base, s, O, col)
        W = (.93, .93, .94)
        for k, P in PIN.items():
            par, org = base, O
            for n, pv in zip(("Proximal", "Middle", "Tip"), P):
                b = add(f"{k}_{n}", .007, np.array(pv) + (0, 12, -4), par, np.array(pv), (1, 0, 0), org, f"{k.lower()}_{n.lower()}"); mesh(b, f"{k}_{n}", pv, W); par, org = b, np.array(pv)
        sw = np.array(SWING); tb = add("Thumb_Base", .035, (-20, 0, 65), base, sw, (0, -1, 0), O, "thumb_servo"); mesh(tb, "Thumb_Base", sw, (.62, .20, .22))
        p1 = UT * LINK["Thumb"][3][0] + WT * LINK["Thumb"][3][1] - DT * 22.0; p2 = UT * LINK["Thumb"][6][0] + WT * LINK["Thumb"][6][1] - DT * 22.0
        a = add("Thumb_Proximal", .010, p1, tb, p1, DT, sw, "thumb_proximal"); mesh(a, "Thumb_Proximal", p1, W); a = add("Thumb_Tip", .008, p2, a, p2, DT, p1, "thumb_tip"); mesh(a, "Thumb_Tip", p2, W)
    else:
        add("hand", 0.45, (36.4, 40, 71.6), fore, np.array([36.4, -20, 71.6]), None, ELBOW, None)
    return m


def _cyl(r, h, at, col):
    c = osim.Cylinder(r, h); c.setColor(osim.Vec3(*col)); return _at(c, at)


def _at(geo, at):
    geo.__at = at; return geo


# cylinders need an offset frame of their own: add them through this small wrapper
_attach = osim.Body.attachGeometry
def _attach_at(self, geo):
    at = getattr(geo, "__at", None)
    if at is None: return _attach(self, geo)
    _attach_at.n = getattr(_attach_at, "n", 0) + 1; f = osim.PhysicalOffsetFrame(f"geo_{_attach_at.n}", self, osim.Transform(osim.Vec3(*[float(q) for q in at]))); self.addComponent(f); f.attachGeometry(geo)
osim.Body.attachGeometry = _attach_at


def add_muscle(m, name, fmax, lopt, points, k_slack, elbow=-1.2):
    """Millard muscle; the tendon slack length is chosen so that the fibre is k_slack x optimal at the given elbow angle"""
    u = osim.Millard2012EquilibriumMuscle(name, fmax, lopt, 0.1, 0.0)
    for i, (b, p) in enumerate(points): u.addNewPathPoint(f"{name}_{i}", m.updBodySet().get(b) if b != "ground" else m.updGround(), osim.Vec3(*[float(q) for q in p]))
    m.addForce(u); s = m.initSystem(); m.updCoordinateSet().get("elbow_flex").setValue(s, elbow, False); m.realizePosition(s); L = u.getGeometryPath().getLength(s)
    if L - k_slack * lopt <= 0.005: raise ValueError(name)
    u.setTendonSlackLength((L - k_slack * lopt) / 1.01); return u


def set_hand(m, s, pos, servo):
    """rod extensions [mm] of index, middle, ring, little, thumb + servo angle [deg] -> joint coordinates"""
    q = {}
    for k, e in zip(("Index", "Middle", "Ring", "Little", "Thumb"), pos):
        a = linkage(LINK[k], e); names = ("proximal", "middle", "tip") if k != "Thumb" else ("proximal", "tip"); prev = 0.0
        for n, w in zip(names, a): q[f"{k.lower()}_{n}"] = w - prev; prev = w
    q["thumb_servo"] = np.radians(servo)
    if m is not None:
        for n, w in q.items(): m.updCoordinateSet().get(n).setValue(s, float(w), False)
    return q


_stl = {}
def load_stl(n):
    if n not in _stl:
        a = np.fromfile(HERE.parent / "Geometry" / f"{n}.stl", dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84); _stl[n] = a["v"].astype(float)
    return _stl[n]


def draw_arm(ax, m, s, act=None, view=(0.55, 0.25, 0.8), see_through=(), obj=None):
    """shaded picture of the current pose straight from the OpenSim model (painter's algorithm)"""
    from matplotlib.collections import PolyCollection
    m.realizePosition(s); d = np.array(view) / np.linalg.norm(view); r = np.cross((0, 1, 0), d); r /= np.linalg.norm(r); u = np.cross(d, r); lt = np.array([.3, .75, .6]); lt /= np.linalg.norm(lt); T, C = [], []
    def put(tri, col, al=1.0):
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; vis = n @ d > 0; sh = .42 + .58 * np.clip(n[vis] @ lt, 0, 1); T.append(tri[vis]); C.append(np.c_[np.clip(np.array(col) * sh[:, None], 0, 1), np.full(vis.sum(), al)])
    def tube(p, q, r0, r1, col, N=18):
        p, q = np.array(p), np.array(q); a = (q - p) / np.linalg.norm(q - p); x = np.cross(a, (0, 0, 1) if abs(a[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); y = np.cross(a, x); K = 14; tri = []
        g = [[p + (q - p) * k / K + (r0 + (r1 - r0) * k / K) * (np.cos(w) * x + np.sin(w) * y) for w in np.linspace(0, 2 * np.pi, N + 1)] for k in range(K + 1)]
        for k in range(K):
            for i in range(N): tri += [[g[k][i], g[k][i + 1], g[k + 1][i + 1]], [g[k][i], g[k + 1][i + 1], g[k + 1][i]]]
        put(np.array(tri), col)
    loc = lambda b, p: np.array([m.getBodySet().get(b).findStationLocationInGround(s, osim.Vec3(*[float(q) for q in p])).get(k) for k in range(3)])
    pv = {"Socket": ("prosthesis", (36.4, -117.5, 71.6)), "Forearm_Shell": ("prosthesis", (36.4, -117.5, 71.6)), "Palm": ("prosthesis", (36.4, -117.5, 71.6)), "Thumb_Base": ("Thumb_Base", SWING)}
    for k, P in PIN.items():
        for n, p in zip(("Proximal", "Middle", "Tip"), P): pv[f"{k}_{n}"] = (f"{k}_{n}", p)
    p1 = UT * LINK["Thumb"][3][0] + WT * LINK["Thumb"][3][1] - DT * 22.0; p2 = UT * LINK["Thumb"][6][0] + WT * LINK["Thumb"][6][1] - DT * 22.0; pv["Thumb_Proximal"] = ("Thumb_Proximal", p1); pv["Thumb_Tip"] = ("Thumb_Tip", p2)
    for n, (b, p) in pv.items():
        X = m.getBodySet().get(b).getTransformInGround(s); R = np.array([[X.R().get(i, j) for j in range(3)] for i in range(3)]); o = np.array([X.p().get(i) for i in range(3)]); col = SOCKET.get(n, (.62, .20, .22) if n == "Thumb_Base" else (.95, .95, .96)); put((load_stl(n) - np.array(p)) * MM @ R.T + o, col, .16 if n in see_through else 1.0)
    if obj is not None: tube(loc("prosthesis", (np.array([-22, *obj]) - (36.4, -117.5, 71.6)) * MM), loc("prosthesis", (np.array([76, *obj]) - (36.4, -117.5, 71.6)) * MM), .0199, .0199, (.96, .62, .04), 30)
    tube(loc("humerus", (0, .29, 0)), loc("humerus", (0, .0, 0)), .013, .011, (.95, .92, .84))
    for sx in (-9, 9): tube(loc("forearm", (sx * MM, .0, 0)), loc("forearm", (sx * MM, .150, 0)), .0065, .0055, (.95, .92, .84))
    for i in range(m.getMuscles().getSize()):
        q = m.getMuscles().get(i); a = (act or {}).get(q.getName(), 0.02); P = q.getGeometryPath().getCurrentPath(s); P = np.array([[P.get(k).getLocationInGround(s).get(c) for c in range(3)] for k in range(P.getSize())]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda w: np.array([np.interp(w * L[-1], L, P[:, c]) for c in range(3)]); big = .0035 + .0075 * np.sqrt(q.getMaxIsometricForce() / 1000); col = np.array(plt.cm.YlOrRd(.30 + .70 * a)[:3]) if a > .03 else np.array([.78, .52, .50])
        w = np.linspace(0, 1, 13); rad = .0018 + big * np.exp(-((w - .42) / .26)**4)
        for k in range(12): tube(at(w[k]), at(w[k + 1]), rad[k], rad[k + 1], col, 10)
    T, C = np.vstack(T), np.vstack(C); o = np.argsort((T @ d).mean(1)); P = np.stack([T @ r, T @ u], -1)[o]; ax.add_collection(PolyCollection(P, facecolors=C[o], edgecolors=C[o] * [1, 1, 1, 0] if see_through else C[o], linewidths=.25, rasterized=True)); ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off")


# upper arm muscles: maximum force [N] and optimal fibre length [m] rounded from the upper-limb literature (Holzbaur et al. 2005), simplified straight paths
UPPER = {"BIC_long": (624, .116, [("humerus", (.028, .285, .010)), ("humerus", (.032, .12, .006)), ("forearm", (.0, .046, -.014))], 1.0), "BIC_short": (436, .132, [("humerus", (.030, .275, -.016)), ("humerus", (.034, .11, -.006)), ("forearm", (.0, .046, -.014))], 1.0),
         "BRA": (987, .086, [("humerus", (.014, .110, 0)), ("forearm", (.004, .030, -.016))], 1.0), "TRI": (1500, .114, [("humerus", (-.020, .27, 0)), ("humerus", (-.024, .05, 0)), ("forearm", (0, -.020, .022))], 1.0)}
BRD = (261, .173, [("humerus", (.012, .075, -.018)), ("forearm", (-.022, .210, -.012))], 1.0)


arm = build(True, "arm_with_prosthesis")
for n, a in UPPER.items(): add_muscle(arm, n, *a)
arm.finalizeConnections(); arm.printToXML(str(HERE / "arm_with_prosthesis.osim"))
nat = build(False, "natural_arm")
for n, a in {**UPPER, "BRD": BRD}.items(): add_muscle(nat, n, *a)
nat.finalizeConnections(); nat.printToXML(str(HERE / "natural_arm.osim"))


def solve(m, elbow_deg, load=0.0):
    """activations that hold the forearm still; load [kg] held in the hand"""
    s = m.initSystem(); c = m.updCoordinateSet().get("elbow_flex"); c.setValue(s, -np.radians(elbow_deg), False); M = m.getMuscles(); names = [M.get(i).getName() for i in range(M.getSize())]
    m.realizePosition(s); e = m.getBodySet().get("forearm").getPositionInGround(s).get(0); W = 0.0
    for i in range(m.getBodySet().getSize()):
        b = m.getBodySet().get(i)
        if b.getName() != "humerus": W += b.getMass() * 9.81 * (b.findStationLocationInGround(s, b.getMassCenter()).get(0) - e)
    grip = m.getBodySet().get("prosthesis").findStationLocationInGround(s, osim.Vec3(0, .1875, -.040)) if m.getBodySet().contains("prosthesis") else m.getBodySet().get("hand").findStationLocationInGround(s, osim.Vec3(0, .09, -.040))
    W += load * 9.81 * (grip.get(0) - e); act, pas, arm_ = [], [], []
    for n in names:
        u = m.updMuscles().get(n); arm_.append(-u.computeMomentArm(s, c)); f = []
        for a in (.01, 1.0):
            for k in names: m.updMuscles().get(k).setActivation(s, a)
            m.realizeVelocity(s); m.equilibrateMuscles(s); m.realizeDynamics(s); f.append(u.getTendonForce(s))
        pas.append(f[0]); act.append(f[1] - f[0])
    G, P = np.array(act) * arm_, float(np.dot(pas, arm_)); r = minimize(lambda x: x @ x, np.full(len(names), .1), jac=lambda x: 2 * x, bounds=[(0, 1)] * len(names), constraints={"type": "eq", "fun": lambda x: G @ x + P - W, "jac": lambda x: G}, method="SLSQP")
    return dict(zip(names, r.x)), W, r.success, dict(zip(names, arm_))


ang = np.arange(10, 126, 10.0); cases = {"natural arm": (nat, 0), "prosthesis": (arm, 0), "natural arm + 0.5 kg": (nat, .5), "prosthesis + 0.5 kg": (arm, .5)}
res = {k: [solve(m, a, w) for a in ang] for k, (m, w) in cases.items()}
fail = sum(not r[2] for v in res.values() for r in v)
fig, ax = plt.subplots(1, 3, figsize=(15.5, 4.7)); sty = {"natural arm": (TEAL, "-"), "prosthesis": (BLUE, "-"), "natural arm + 0.5 kg": (TEAL, "--"), "prosthesis + 0.5 kg": (BLUE, "--")}
for k, (c, l) in sty.items():
    ax[0].plot(ang, [r[1] for r in res[k]], color=c, ls=l, lw=2.2, label=k); ax[1].plot(ang, [100 * max(r[0]["BIC_long"], r[0]["BRA"]) for r in res[k]], color=c, ls=l, lw=2.2, label=k)
ax[0].set(xlabel="elbow flexion [deg]", ylabel="elbow torque to hold [N m]", title="Load on the elbow"); ax[1].set(xlabel="elbow flexion [deg]", ylabel="highest flexor activation [%]", title="Muscle effort"); ax[0].legend(fontsize=9)
for n, c in zip(("BIC_long", "BRA", "TRI"), (ORANGE, PURPLE, GREY)): ax[2].plot(ang, [1000 * r[3][n] for r in res["prosthesis"]], color=c, lw=2.2, label=n)
ax[2].set(xlabel="elbow flexion [deg]", ylabel="moment arm [mm] (+ = flexion)", title="Moment arms in the model"); ax[2].legend(fontsize=9); fig.tight_layout(); fig.savefig(OUT / "01_elbow_load.png")

# ---------------------------------------------------------------- session driven by the EEG recording
d = read_csv("input_closed_loop.csv"); t = d["time_s"]; pos = np.column_stack([d["pos_" + k] for k in ("index", "middle", "ring", "little", "thumb")]); hold = d["force_index"] > .1
servo = np.zeros(len(t)); on = (d["mode"] == 1) | (d["mode"] == 2)
for i in range(1, len(t)): servo[i] = servo[i-1] + np.clip(50 * (on[i] or pos[i, 4] > 2.6) - servo[i-1], -120 * (t[i] - t[i-1]), 120 * (t[i] - t[i-1]))
elbow = 20 + 70 / (1 + np.exp(-(t - 12) / .8)); Q = [set_hand(None, None, p, w) for p, w in zip(pos, servo)]; cols = {"elbow_flex": -np.radians(elbow), **{k: np.array([q[k] for q in Q]) for k in Q[0]}}; write_mot("case2_eeg_motion.mot", t, cols)
g = np.arange(20, 91, 5.0); tab = {w: [solve(arm, a, w) for a in g] for w in (0.0, 0.3)}; act = {n: np.where(hold, np.interp(elbow, g, [r[0][n] for r in tab[.3]]), np.interp(elbow, g, [r[0][n] for r in tab[0.0]])) for n in ("BIC_long", "BIC_short", "BRA")}
fig, ax = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True); ax[0].plot(t, elbow, color=GREY, lw=2, label="elbow (prescribed)")
for n, c in zip(("proximal", "middle", "tip"), (BLUE, TEAL, ORANGE)): ax[0].plot(t, -np.degrees(cols[f"index_{n}"] - cols[f"index_{n}"][0]), color=c, lw=2, label=f"index {dict(proximal='MCP', middle='PIP', tip='DIP')[n]}")
ax[0].set(ylabel="flexion [deg]", title="Case 2 with EEG: arm and prosthetic hand (real EEG recording, simulated arm and hand)")
for n, c in zip(act, (ORANGE, RED, PURPLE)): ax[1].plot(t, 100 * act[n], color=c, lw=2, label=n)
ax[1].set(ylabel="activation [%]"); ax[2].plot(t, pos @ np.ones(5) * 0 + d["force_index"], color=BLUE, lw=2, label="index"); ax[2].plot(t, d["force_thumb"], color=RED, lw=1.6, label="thumb"); ax[2].set(ylabel="fingertip force [N]", xlabel="time [s]")
for a in ax: a.legend(loc="center left", bbox_to_anchor=(1.01, .5))
fig.savefig(OUT / "02_session_eeg.png")
fig, ax = plt.subplots(1, 3, figsize=(17, 7)); s = arm.initSystem(); O_, C_ = [2.1] * 5, [5.67, 7.80, 5.67, 4.32, 6.93]
for a, e, p, w, n, ob in zip(ax, (20, 60, 90), (O_, O_, C_), (0, 50, 50), ("Relaxed: hand open", "Reaching, thumb turned by the servo", "Focused: object held"), (None, None, (70.0, 31.3))):
    ac = solve(arm, e, .3 if ob else 0)[0]; s = arm.initSystem(); set_hand(arm, s, p, w); arm.updCoordinateSet().get("elbow_flex").setValue(s, -np.radians(e), False); draw_arm(a, arm, s, ac, obj=ob); a.set_title(n)
fig.suptitle("Case 2 with EEG: OpenSim model of the arm with the CAD hand (muscle colour = activation)", fontweight="bold"); fig.savefig(OUT / "03_arm_poses.png")
i9 = int(np.argmin(abs(ang - 90))); f = lambda k: (res[k][i9][1], 100 * max(res[k][i9][0]["BIC_long"], res[k][i9][0]["BRA"]))
write_table("elbow_load.csv", ["elbow_deg"] + [f"{k}_{q}" for k in cases for q in ("torque_Nm", "max_activation")], np.column_stack([ang] + [[(r[1], max(r[0]["BIC_long"], r[0]["BRA"]))[j] for r in res[k]] for k in cases for j in (0, 1)]))
report(["CASE 2 PROSTHETIC HAND - EEG - OPENSIM " + osim.GetVersion(), f"Mass beyond the elbow: natural 1.65 kg, prosthesis 0.70 kg of forearm + 0.763 kg of device (upper-bound mass)",
        *[f"Elbow at 90 deg, {k}: torque {f(k)[0]:.2f} N m, highest flexor activation {f(k)[1]:.1f} %" for k in cases], f"Static optimisation converged in {sum(len(v) for v in res.values()) - fail} of {sum(len(v) for v in res.values())} postures",
        "Real: the EEG recording behind the hand motion. Simulated: arm, muscles and hand. Muscle paths are simplified; maximum forces are literature values."])
