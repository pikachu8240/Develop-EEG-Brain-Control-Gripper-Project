"""Signal conditioning: mains-alias handling and artifact detection."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import numpy as np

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
