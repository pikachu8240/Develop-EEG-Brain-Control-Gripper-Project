"""Scale-free spectral/time features for EEG windows.

Why scale-free?  Absolute amplitude depends on electrode contact, amplifier gain and the DC bias
network, so it does not transfer between sessions. Ratios of band powers do.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

import numpy as np

from .config import BANDS, HOP_S, WINDOW_S
from .preprocess import mains_exclusions

FEATURE_NAMES: List[str] = [
    "rel_delta", "rel_theta", "rel_alpha", "rel_beta",
    "log_theta_alpha", "log_beta_alpha", "log_engagement",
    "spec_entropy", "sef90", "hjorth_mobility", "hjorth_complexity", "zcr", "kurtosis",
]
EXTRA_NAMES = ["log_rms", "engagement"]   # informative but gain-dependent: reported, not used by the classifier


def _band_edges(fs: float) -> Dict[str, Tuple[float, float]]:
    nyq = fs / 2
    edges = dict(BANDS)
    edges["beta"] = (BANDS["beta"][0], min(BANDS["beta"][1], 0.9 * nyq))
    return edges


def detrend(x: np.ndarray) -> np.ndarray:
    """Subtract the straight line that fits best."""
    k = np.arange(x.size) - (x.size - 1) / 2.0
    return x - x.mean() - k * (k @ x) / (k @ k)


def welch(x: np.ndarray, fs: float, n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Power spectral density: mean of the periodograms of half-overlapping segments of n samples with a Hann window."""
    w = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)
    seg = np.array([x[a:a + n] for a in range(0, x.size - n + 1, n - n // 2)]) * w
    p = np.mean(np.abs(np.fft.rfft(seg, axis=1)) ** 2, axis=0) / (fs * (w @ w))
    p[1:None if n % 2 else -1] *= 2                                  # one-sided spectrum
    return np.fft.rfftfreq(n, 1 / fs), p


def window_features(x: np.ndarray, fs: float) -> Dict[str, float]:
    x = np.asarray(x, float)
    x = detrend(x)
    nper = int(min(x.size, max(16, round(2.0 * fs))))
    f, p = welch(x, fs, nper)

    edges = _band_edges(fs)
    f_hi = edges["beta"][1]
    keep = (f >= edges["delta"][0]) & (f <= f_hi)
    for lo, hi in mains_exclusions(fs):
        keep &= ~((f >= lo) & (f <= hi))
    df = f[1] - f[0]

    def bp(lo: float, hi: float) -> float:
        m = keep & (f >= lo) & (f < hi)
        return float(p[m].sum() * df)

    total = float(p[keep].sum() * df) + 1e-18
    d, t, a, b = (bp(*edges[k]) for k in ("delta", "theta", "alpha", "beta"))
    rel = {k: v / total for k, v in zip(("delta", "theta", "alpha", "beta"), (d, t, a, b))}

    pn = p[keep] / (p[keep].sum() + 1e-18)
    spec_entropy = float(-(pn * np.log(pn + 1e-18)).sum() / np.log(max(pn.size, 2)))
    c = np.cumsum(pn)
    sef90 = float(f[keep][min(np.searchsorted(c, 0.9), pn.size - 1)])

    dx, ddx = np.diff(x), np.diff(x, 2)
    vx, vdx, vddx = np.var(x) + 1e-18, np.var(dx) + 1e-18, np.var(ddx) + 1e-18
    mobility = float(np.sqrt(vdx / vx))
    complexity = float(np.sqrt(vddx / vdx) / mobility)
    zcr = float(np.mean(np.diff(np.signbit(x)) != 0))

    return {
        "rel_delta": rel["delta"], "rel_theta": rel["theta"], "rel_alpha": rel["alpha"], "rel_beta": rel["beta"],
        # log-ratios: the raw ratios are extremely heavy-tailed (alpha -> 0 gives ratios of 1e3+)
        "log_theta_alpha": float(np.log10((t + 1e-12) / (a + 1e-12))),
        "log_beta_alpha": float(np.log10((b + 1e-12) / (a + 1e-12))),
        "log_engagement": float(np.log10((b + 1e-12) / (a + t + 1e-12))),
        "engagement": b / (a + t + 1e-18),   # Pope et al. 1995 index (reported, not a model input)
        "spec_entropy": spec_entropy, "sef90": sef90,
        "hjorth_mobility": mobility, "hjorth_complexity": complexity, "zcr": zcr,
        "kurtosis": float(np.mean((x - x.mean()) ** 4) / np.var(x) ** 2 - 3.0) if np.var(x) > 0 else float("nan"),
        "log_rms": float(np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)),
    }


def feature_vector(x: np.ndarray, fs: float) -> np.ndarray:
    d = window_features(x, fs)
    return np.array([d[k] for k in FEATURE_NAMES], float)


def window_slices(n: int, fs: float, win_s: float = WINDOW_S, hop_s: float = HOP_S) -> Iterable[Tuple[int, int]]:
    w, h = int(round(win_s * fs)), max(1, int(round(hop_s * fs)))
    for s in range(0, n - w + 1, h):
        yield s, s + w
