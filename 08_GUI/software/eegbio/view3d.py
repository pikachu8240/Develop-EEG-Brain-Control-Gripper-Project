"""Small software renderer for the 3D hand on the page "Live" (numpy + the Agg rasterizer of matplotlib, no OpenGL needed).

One model per device: 08_GUI/models3d/case1.npz (HERO glove on a hand) and case2.npz (prosthetic hand), reduced from the CAD.
Every vertex follows one or two bones. The bone transforms are tables over the relative actuator travel x
(0 = open hand, x of the contact = object touched), so a pose is a table lookup and one matrix product.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.transforms import IdentityTransform

FINGERS = ("index", "middle", "ring", "little", "thumb")
# colours of a finger over force / force limit: contact, half of the limit, at the limit
RAMP_X = np.array([0.0, 0.03, 0.45, 0.80, 1.0])
RAMP = np.array([[34, 197, 94], [34, 197, 94], [250, 204, 21], [249, 115, 22], [220, 38, 38]], float) / 255.0


def force_color(ratio: float) -> np.ndarray:
    """RGB (0-1) of a finger that uses the fraction `ratio` of its force limit."""
    return np.array([np.interp(ratio, RAMP_X, RAMP[:, k]) for k in range(3)])


def _rot(axis, deg: float) -> np.ndarray:
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = np.radians(deg)
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


class Hand3D:
    """Mesh, pose and picture of one device."""

    def __init__(self, path: Path) -> None:
        d = np.load(path)
        self.V, self.N = d["V"].astype(np.float32), d["N"].astype(np.float32) / 127.0
        self.base = d["C"].astype(np.float32) / 255.0
        self.ao = 0.30 + 0.70 * (d["A"].astype(np.float32) / 255.0)
        self.F = d["F"].astype(np.int64)
        self.b0, self.b1 = d["B"][:, 0].astype(int), d["B"][:, 1].astype(int)
        self.w = (d["W"].astype(np.float32) / 255.0)[:, None, None]
        self.finger, self.mask = d["G"].astype(int), d["Q"].astype(np.float32)[:, None] / 255.0
        self.M, self.X, self.bone_finger = d["M"], d["X"], d["BF"].astype(int)
        self.obj = int(d["OBJ"])
        self.center, self.half, self.dir0 = d["center"].astype(float), float(d["half"]), d["dir"].astype(float)
        self.reset_view()

    # ------------------------------------------------------------------ camera
    def reset_view(self, direction=None, up=(0.0, 0.0, 1.0)) -> None:
        """Look at the hand from `direction` (vector from the hand to the viewer); no argument = first view."""
        z = np.asarray(self.dir0 if direction is None else direction, float)
        z = z / np.linalg.norm(z)
        x = np.cross(up, z)
        x /= np.linalg.norm(x)
        self.R = np.array([x, np.cross(z, x), z])           # rows: right, up, towards the viewer
        self.zoom = 1.0
        self.pan = np.zeros(2)

    def rotate(self, dx: float, dy: float) -> None:
        """Turn the hand with the mouse: dx, dy in pixels."""
        self.R = _rot((1, 0, 0), 0.45 * dy) @ _rot((0, 1, 0), 0.45 * dx) @ self.R

    def set_zoom(self, factor: float) -> None:
        self.zoom = float(min(4.0, max(0.5, self.zoom * factor)))

    # ------------------------------------------------------------------ pose
    def pose(self, x) -> tuple:
        """Vertices and normals for the relative travel x of the five fingers (order: FINGERS)."""
        x = np.clip(np.append(np.asarray(x, float), 0.0), self.X[0], self.X[-1])
        u = (x[self.bone_finger] - self.X[0]) / (self.X[1] - self.X[0])
        i = np.minimum(u.astype(int), len(self.X) - 2)
        f = (u - i)[:, None, None]
        j = np.arange(len(i))
        T = (self.M[i, j] * (1 - f) + self.M[i + 1, j] * f).astype(np.float32)
        A = T[self.b0] * self.w + T[self.b1] * (1 - self.w)
        return np.einsum("nij,nj->ni", A[:, :, :3], self.V) + A[:, :, 3], np.einsum("nij,nj->ni", A[:, :, :3], self.N)

    # ------------------------------------------------------------------ picture
    def render(self, width: int, height: int, x, ratio, show_object: bool = True) -> np.ndarray:
        """RGBA picture (height, width, 4). x: travel of the fingers, ratio: fingertip force / force limit of each finger."""
        V, N = self.pose(x)
        R = self.R.astype(np.float32)
        P = (V - self.center.astype(np.float32)) @ R.T
        n = N @ R.T
        scale = 0.5 * min(width * 1.2, height * 1.15) / self.half * self.zoom
        sx = P[:, 0] * scale + width / 2 + self.pan[0]
        sy = P[:, 1] * scale + height / 2 - self.pan[1]

        # light: key from the upper left, fill from the right, a little highlight
        def lamp(v):
            v = np.array(v, np.float32)
            return np.maximum(n @ (v / np.linalg.norm(v)), 0.0)
        key, fill = lamp((-0.45, 0.65, 0.75)), lamp((0.8, 0.1, 0.45))
        light = (0.34 + 0.66 * key + 0.20 * fill) * self.ao
        spec = 0.22 * lamp((-0.25, 0.40, 0.95)) ** 24 * self.ao
        col = self.base.copy()
        for k, r in enumerate(np.asarray(ratio, float)):
            if r > 0.005:
                s = self.finger == k
                m = 0.88 * self.mask[s]
                col[s] = col[s] * (1 - m) + force_color(r).astype(np.float32) * m
        rgb = np.clip(col * light[:, None] + spec[:, None], 0.0, 1.0)

        F = self.F if show_object else self.F[:self.obj]
        a, b, c = F[:, 0], F[:, 1], F[:, 2]
        area = (sx[b] - sx[a]) * (sy[c] - sy[a]) - (sx[c] - sx[a]) * (sy[b] - sy[a])
        lo = np.minimum(np.minimum(sx[a], sx[b]), sx[c])
        hi = np.maximum(np.maximum(sx[a], sx[b]), sx[c])
        F = F[(area > 0.02) & (hi > 0) & (lo < width)]              # front side only
        z = P[:, 2]
        F = F[np.argsort(z[F[:, 0]] + z[F[:, 1]] + z[F[:, 2]])]     # far triangles first
        pts = np.stack([sx, sy], axis=1)[F].astype(np.float64)
        cols = np.concatenate([rgb, np.ones((len(rgb), 1), np.float32)], axis=1)[F].astype(np.float64)
        ren = RendererAgg(int(width), int(height), 72.0)
        gc = ren.new_gc()
        ren.draw_gouraud_triangles(gc, pts, cols, IdentityTransform())
        return np.asarray(ren.buffer_rgba())
