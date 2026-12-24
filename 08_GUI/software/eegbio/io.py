"""Loading recordings written by the GUI (CSV: timestamp_iso, raw, voltage)."""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np


@dataclass
class Recording:
    name: str
    volts: np.ndarray          # float64, volts
    fs: float                  # effective sampling rate (Hz), N / duration
    duration_s: float
    n_dropped: int             # rows without a valid voltage (serial glitches)
    quant_step_v: float        # smallest non-zero voltage step actually present in the file

    @property
    def n(self) -> int:
        return int(self.volts.size)


def _number(text: str) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return math.nan


def _time(text: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def load_recording(path: str | Path, min_samples: int = 200) -> Optional[Recording]:
    """Read one CSV. Returns None for empty / too-short files.

    The sampling rate is *estimated* from the first/last timestamp. Individual timestamps are
    NOT reliable (they are PC arrival times and the serial buffer delivers samples in bursts),
    but the mean rate over a whole recording is.
    """
    path = Path(path)
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        rd = csv.DictReader(fh)
        if not {"timestamp_iso", "voltage"} <= set(rd.fieldnames or ()):
            return None
        rows = [(_time(r["timestamp_iso"]), _number(r["voltage"])) for r in rd]
    good = [(t, v) for t, v in rows if t is not None and math.isfinite(v)]
    if len(good) < min_samples:
        return None
    volts = np.array([v for _, v in good], float)
    dur = (good[-1][0] - good[0][0]).total_seconds()
    if dur <= 0:
        return None
    uniq = np.unique(np.round(volts, 6))
    step = float(np.min(np.diff(uniq))) if uniq.size > 1 else math.nan
    return Recording(path.stem, volts, (volts.size - 1) / dur, dur, len(rows) - len(good), step)


def load_all(folder: str | Path) -> list[Recording]:
    out = []
    for p in sorted(Path(folder).glob("*.csv")):
        r = load_recording(p)
        if r is not None:
            out.append(r)
    return out
