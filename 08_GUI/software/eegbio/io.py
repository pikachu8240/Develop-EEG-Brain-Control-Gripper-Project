"""Loading recordings written by the GUI (CSV: timestamp_iso, raw, voltage)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd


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


def load_recording(path: str | Path, min_samples: int = 200) -> Optional[Recording]:
    """Read one CSV. Returns None for empty / too-short files.

    The sampling rate is *estimated* from the first/last timestamp. Individual timestamps are
    NOT reliable (they are PC arrival times and the serial buffer delivers samples in bursts),
    but the mean rate over a whole recording is.
    """
    path = Path(path)
    df = pd.read_csv(path)
    if "voltage" not in df.columns or len(df) < 3:
        return None
    ts = pd.to_datetime(df["timestamp_iso"], errors="coerce")
    n_all = len(df)
    v = pd.to_numeric(df["voltage"], errors="coerce")
    ok = v.notna() & ts.notna()
    n_dropped = int((~ok).sum())
    v, ts = v[ok], ts[ok]
    if len(v) < min_samples:
        return None
    dur = float((ts.iloc[-1] - ts.iloc[0]).total_seconds())
    if dur <= 0:
        return None
    fs = (len(v) - 1) / dur
    uniq = np.unique(np.round(v.to_numpy(), 6))
    step = float(np.min(np.diff(uniq))) if uniq.size > 1 else float("nan")
    return Recording(path.stem, v.to_numpy(float), fs, dur, n_dropped + (n_all - len(df)), step)


def load_all(folder: str | Path) -> list[Recording]:
    out = []
    for p in sorted(Path(folder).glob("*.csv")):
        r = load_recording(p)
        if r is not None:
            out.append(r)
    return out
