"""Signal conditioning: mains-alias handling, artifact detection, causal streaming filters."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
from scipy import signal

from .config import MAINS_HZ

# Hard limits for the *conditioned* signal at the ADC input (volts). The ADS1115 is powered from
# 3.3 V/5 V, so values outside this window are rail hits or serial glitches, not EEG.
ADC_MIN_V, ADC_MAX_V = 0.05, 3.25
MAX_WINDOW_P2P_V = 1.0      # peak-to-peak above this inside a 3 s window = motion/electrode pop
MIN_WINDOW_STD_V = 0.002    # below this the input is flat (electrode off / amplifier saturated)


def alias_freq(f: float, fs: float) -> float:
    """Frequency at which a tone of f Hz appears after sampling at fs Hz (folded into 0..fs/2)."""
    r = f % fs
    return min(r, fs - r)


def mains_exclusions(fs: float, half_width: float = 0.7) -> List[Tuple[float, float]]:
    """Frequency intervals to ignore because mains interference (50/60 Hz and harmonics) lands there.

    At fs ~ 37 Hz, 50 Hz mains aliases to |50-37| = 13 Hz, i.e. INSIDE the EEG band. We cannot
    remove it by analogue filtering after the fact, so the spectral estimator simply skips it.
    """
    nyq = fs / 2
    out = []
    for m in MAINS_HZ:
        for h in (1,):
            fa = alias_freq(m * h, fs)
            if 0.3 < fa < nyq - 0.2:
                out.append((fa - half_width, fa + half_width))
    # merge overlaps
    out.sort()
    merged: List[Tuple[float, float]] = []
    for lo, hi in out:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


@dataclass
class WindowQuality:
    ok: bool
    reason: str = "ok"      # ok | flat | rail | motion


def window_quality(x: np.ndarray) -> WindowQuality:
    """Decide whether a window is usable. Order matters: rail/glitch first, then flat, then motion."""
    if x.size == 0 or not np.all(np.isfinite(x)):
        return WindowQuality(False, "rail")
    if x.min() < ADC_MIN_V or x.max() > ADC_MAX_V:
        return WindowQuality(False, "rail")
    if np.std(x) < MIN_WINDOW_STD_V:
        return WindowQuality(False, "flat")
    if np.ptp(x) > MAX_WINDOW_P2P_V:
        return WindowQuality(False, "motion")
    return WindowQuality(True)


def despike(x: np.ndarray, k: float = 8.0) -> Tuple[np.ndarray, float]:
    """Replace isolated outliers (> k robust sigmas from the median) by linear interpolation."""
    x = np.asarray(x, float).copy()
    med = np.median(x)
    mad = np.median(np.abs(x - med)) * 1.4826 + 1e-12
    bad = np.abs(x - med) > k * mad
    frac = float(bad.mean())
    if bad.any() and not bad.all():
        idx = np.arange(x.size)
        x[bad] = np.interp(idx[bad], idx[~bad], x[~bad])
    return x, frac


class StreamingFilter:
    """Causal band-pass (+ optional notch) usable sample-by-sample or in blocks (GUI display)."""

    def __init__(self, fs: float, lo: float = 0.5, hi: float | None = None, notch_alias: bool = True):
        nyq = fs / 2
        hi = hi if hi is not None else min(30.0, 0.9 * nyq)
        self.sos = signal.butter(2, [lo / nyq, hi / nyq], btype="band", output="sos")
        sos_list = [self.sos]
        if notch_alias:
            for lo_f, hi_f in mains_exclusions(fs, half_width=0.0):
                f0 = lo_f  # half_width = 0 -> centre
                if 0.5 < f0 < nyq * 0.98:
                    b, a = signal.iirnotch(f0 / nyq, Q=20.0)
                    sos_list.append(signal.tf2sos(b, a))
        self.sos = np.vstack(sos_list)
        self.zi = np.zeros((self.sos.shape[0], 2))
        self._primed = False

    def process(self, block: np.ndarray) -> np.ndarray:
        block = np.asarray(block, float)
        if block.size == 0:
            return block
        if not self._primed:  # start from the DC level so there is no huge startup transient
            self.zi = signal.sosfilt_zi(self.sos) * 0.0
            self._primed = True
            block = block - block[0]
            self._dc = block[0] if False else None
        y, self.zi = signal.sosfilt(self.sos, block, zi=self.zi)
        return y


def bandpass_zero_phase(x: np.ndarray, fs: float, lo: float = 0.5, hi: float | None = None) -> np.ndarray:
    nyq = fs / 2
    hi = hi if hi is not None else min(30.0, 0.9 * nyq)
    sos = signal.butter(2, [lo / nyq, hi / nyq], btype="band", output="sos")
    return signal.sosfiltfilt(sos, x - np.mean(x))
