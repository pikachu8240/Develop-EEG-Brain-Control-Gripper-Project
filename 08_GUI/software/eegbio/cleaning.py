"""Optional cleaning steps studied in V9 (see cleaning_study.py). The deployed pipeline uses only the quality gate,
a linear detrend and the alias-band exclusion; these functions are the candidates that were compared."""
from __future__ import annotations
import numpy as np
from scipy import signal
from .preprocess import alias_freq, despike
from .config import MAINS_HZ


def alias_notch(x: np.ndarray, fs: float, q: float = 8.0) -> np.ndarray:
    """Zero-phase notch at the aliased mains frequency (50 Hz -> |50 - fs| ~ 13 Hz at fs ~ 37 Hz)."""
    fa = alias_freq(MAINS_HZ[0], fs)
    if not (0.5 < fa < fs / 2 - 0.5):
        return np.asarray(x, float)
    b, a = signal.iirnotch(fa, q, fs=fs)
    return signal.filtfilt(b, a, np.asarray(x, float), padlen=min(3 * max(len(a), len(b)), len(x) - 1))


def clean_window(x: np.ndarray, fs: float, despike_k: float | None = None, notch: bool = False) -> np.ndarray:
    y = np.asarray(x, float)
    if despike_k:
        y, _ = despike(y, despike_k)
    if notch:
        y = alias_notch(y, fs)
    return y
