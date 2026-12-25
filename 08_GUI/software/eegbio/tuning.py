"""Settings of the hand for one person: a small neural network looks at 5 s of rest and 5 s of contraction and chooses the EMG thresholds.

The network was trained on simulated persons (weak and strong muscles, tremor, spasms, tired muscles, several converters of the boards).
No EMG of real persons was used. Train again:  python -m eegbio.tuning
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

MODEL = Path(__file__).resolve().parents[1] / "models" / "auto_settings.npz"
FC = 50                                              # EMG lines per second of every board
DEFAULT = {"on": 20.0, "off": 12.0, "hold": 250.0}   # [%], [%], [ms]
LOW, HIGH = np.array([6.0, 3.0, 60.0]), np.array([55.0, 45.0, 500.0])
FEATURES = ("rest_spread", "rest_peak", "hold_spread", "hold_low", "hold_drift", "tremor", "rest_to_max", "step")


def features(rest_mv, hold_mv) -> tuple:
    """(8 features, rest level [mV], level of the contraction [mV]) of the two recordings."""
    r, h = np.asarray(rest_mv, float), np.asarray(hold_mv, float)
    r, h = r[len(r) // 5:], h[len(h) // 5:]                          # the first second is the reaction time
    lo, hi = float(np.mean(r)), float(np.percentile(h, 80))
    span = max(hi - lo, 1.0)
    u, v = (r - lo) / span, (h - lo) / span
    k = np.arange(v.size) / max(v.size - 1, 1)
    drift = float(np.polyfit(k, v, 1)[0]) if v.size > 2 else 0.0
    d = np.diff(np.unique(np.round(np.concatenate((r, h)), 1)))
    return np.array([u.std(), np.percentile(u, 98), v.std(), np.percentile(v, 5), drift, np.abs(np.diff(v)).mean(), lo / max(hi, 1.0), (d.min() if d.size else 1.0) / span]), lo, hi


class AutoSettings:
    def __init__(self, path: Path = MODEL) -> None:
        with np.load(path) as z:
            self.w = [z[f"w{i}"] for i in range(3)]
            self.b = [z[f"b{i}"] for i in range(3)]
            self.mean, self.std = z["mean"], z["std"]
            self.quality = {k: float(z[k]) for k in ("err_default", "err_model", "err_best", "persons_train", "persons_test")}

    def predict(self, x) -> np.ndarray:
        """[on %, off %, confirmation time ms]; rows = persons."""
        y = (np.atleast_2d(x) - self.mean) / self.std
        for i, (w, b) in enumerate(zip(self.w, self.b)):
            y = y @ w + b
            if i < 2:
                y = np.maximum(y, 0.0)
        y = np.clip(y * (HIGH - LOW) + LOW, LOW, HIGH)
        y[:, 1] = np.minimum(y[:, 1], 0.85 * y[:, 0])
        y[:, 2] = np.maximum(y[:, 2], 150.0)                          # a twitch of 0.12 s must never move the hand
        return y

    def settings(self, rest_mv, hold_mv) -> dict:
        """Settings and calibration of the person. Raises ValueError with a reason when the recording cannot be used."""
        if len(rest_mv) < 2 * FC or len(hold_mv) < 2 * FC:
            raise ValueError("short")
        x, lo, hi = features(rest_mv, hold_mv)
        if hi - lo < 60 or x[0] > 0.35:                              # no clear difference between rest and contraction
            raise ValueError("unclear")
        on, off, hold = self.predict(x)[0]
        return {"on": round(float(on)), "off": round(float(off)), "hold": round(float(hold) / 10) * 10, "rest_mv": lo, "max_mv": hi}


# ----------------------------------------------------------------------------- training
def _persons(n: int, rng) -> dict:
    """Random persons: everything relative to their own maximum contraction."""
    return {
        "rest": rng.uniform(20, 400, n), "span": np.exp(rng.uniform(np.log(80), np.log(2600), n)),      # [mV]
        "noise": np.exp(rng.uniform(np.log(.008), np.log(.09), n)),                 # noise at rest
        "ripple": rng.uniform(.03, .25, n),                                         # noise of the contraction
        "tone": rng.uniform(0, .18, n) * (rng.random(n) < .4),                      # muscle that never relaxes completely
        "tremor": rng.uniform(0, .25, n) * (rng.random(n) < .35), "tremor_hz": rng.uniform(4, 8, n),
        "spasm": rng.uniform(.15, .8, n) * (rng.random(n) < .5), "spasm_s": rng.uniform(.06, .28, n),
        "fatigue": rng.uniform(0, .5, n) * (rng.random(n) < .5),
        "weak": rng.uniform(.25, .7, n),                                            # effort of daily use, relative to the maximum
        "step": rng.choice([3300 / 4095, 5000 / 1023, 3300 / 1023], n),             # converter: ESP32 and Pico, Arduino, ESP8266
    }


def _record(p: dict, effort: np.ndarray, rng, spasms: bool) -> np.ndarray:
    """Envelope [mV], shape (persons, samples), of the wanted effort 0..1."""
    n, m = effort.shape
    t = np.arange(m) / FC
    c = lambda k: p[k][:, None]                                                      # noqa: E731
    act = np.zeros_like(effort)
    a = np.zeros(n)
    for i in range(m):
        a += (1 - np.exp(-1 / FC / 0.12)) * (effort[:, i] - a)
        act[:, i] = a
    act = act * (1 - c("fatigue") * np.minimum(np.cumsum(effort, 1) / FC / 25, 1))
    x = act * (1 + c("ripple") * rng.standard_normal((n, m))) + c("tone") * (1 + .3 * np.sin(2 * np.pi * .15 * t)) + c("noise") * np.abs(rng.standard_normal((n, m)))
    x += c("tremor") * act * np.sin(2 * np.pi * c("tremor_hz") * t)
    if spasms:
        for _ in range(4):
            s = rng.uniform(1, m / FC - 1, n)[:, None]
            x += c("spasm") * ((t >= s) & (t < s + c("spasm_s")))
    y = c("rest") + c("span") * np.maximum(x, 0)
    return np.minimum(np.round(y / c("step")) * c("step"), 3300)


def _errors(u: np.ndarray, wish: np.ndarray, on, off, hold) -> np.ndarray:
    """Share of the time in which the hand does not do what the person wants; a wrong closing counts double. on, off [0-1], hold [s] per person."""
    n, m = u.shape
    g, k, bad = np.zeros(n, bool), np.zeros(n), np.zeros(n)
    need = np.maximum(1, np.round(hold * FC))
    for i in range(m):
        k = np.where(np.where(g, u[:, i] < off, u[:, i] > on), k + 1, 0)
        flip = k >= need
        g, k = g ^ flip, np.where(flip, 0, k)
        bad += np.where(g & ~wish[:, i], 2.0, 1.0) * (g != wish[:, i])
    return bad / m


def _dataset(n: int, rng, search: bool = True):
    p = _persons(n, rng)
    sec = lambda s, v: np.full((n, int(s * FC)), v, float)                           # noqa: E731
    rest, hold = _record(p, sec(5, 0), rng, False), _record(p, sec(5, 1), rng, False)
    fx = [features(a, b) for a, b in zip(rest, hold)]
    X, lo, hi = np.array([f[0] for f in fx]), np.array([f[1] for f in fx]), np.array([f[2] for f in fx])
    wish = np.zeros((n, 30 * FC), bool)                                              # 30 s of use: three grasps of different length
    for a in (3, 12, 21):
        s, d = rng.uniform(a, a + 2, n), rng.uniform(2, 6, n)
        t = np.arange(wish.shape[1]) / FC
        wish |= (t >= s[:, None]) & (t < (s + d)[:, None])
    y = _record(p, wish * p["weak"][:, None], rng, True)
    u = np.clip((y - lo[:, None]) / np.maximum(hi - lo, 1)[:, None], 0, 1.2)
    grid = [(a, a * r, h) for a in (.08, .12, .16, .20, .25, .31, .38, .46) for r in (.45, .6, .8) for h in (.16, .2, .25, .3, .42)]
    cost = np.stack([_errors(u, wish, a, b, h) for a, b, h in grid], 1) if search else None
    return X, u, wish, np.array(grid), cost


def train(n_train: int = 12000, n_test: int = 1000, seed: int = 7, path: Path = MODEL) -> dict:
    from sklearn.neural_network import MLPRegressor
    rng = np.random.default_rng(seed)
    X, _, _, grid, cost = _dataset(n_train, rng)
    w = np.exp(-(cost - cost.min(1, keepdims=True)) / .01)                           # mean of all nearly best settings
    Y = (w @ grid / w.sum(1, keepdims=True) * [100, 100, 1000] - LOW) / (HIGH - LOW)
    mean, std = X.mean(0), X.std(0) + 1e-9
    net = MLPRegressor(hidden_layer_sizes=(32, 32), max_iter=400, early_stopping=True, random_state=seed).fit((X - mean) / std, Y)
    path.parent.mkdir(exist_ok=True)
    save = dict(mean=mean, std=std, **{f"w{i}": a for i, a in enumerate(net.coefs_)}, **{f"b{i}": a for i, a in enumerate(net.intercepts_)})
    keys = ("err_default", "err_model", "err_best", "persons_train", "persons_test")
    np.savez(path, **save, **dict.fromkeys(keys, 0.0))
    X, u, wish, grid, cost = _dataset(n_test, np.random.default_rng(seed + 1))       # persons the network has never seen
    q = AutoSettings(path).predict(X) / [100, 100, 1000]
    one = np.ones(n_test)
    res = (100 * _errors(u, wish, .20 * one, .12 * one, .25 * one).mean(), 100 * _errors(u, wish, q[:, 0], q[:, 1], q[:, 2]).mean(), 100 * cost.min(1).mean(), n_train, n_test)
    np.savez(path, **save, **dict(zip(keys, res)))
    return dict(zip(keys, res))


if __name__ == "__main__":
    print(train())
