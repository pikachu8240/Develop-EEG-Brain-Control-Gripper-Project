"""Mental state from the EEG: classifier (Random Forest) and streaming estimator.

The 2026-12-02 recordings carry no ground-truth labels. The classifier was trained on pseudo-labels (clusters of windows, named by
their EEG engagement index), so its accuracy measures self-consistency, NOT clinical validity. The model file is made by training.py.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Deque, Dict, List, Optional

import numpy as np

from .config import FOCUSED, HOP_S, RELAXED, SLEEPY, WINDOW_S
from .features import window_features
from .preprocess import window_quality


class Forest:
    """Random Forest stored as plain arrays, so that the program needs no machine-learning library. A leaf has left = -1."""

    def __init__(self, path: Path):
        with np.load(path) as z:
            self.features = [str(n) for n in z["features"]]
            self.classes = [int(c) for c in z["classes"]]
            self.roots, self.feature, self.threshold, self.left, self.right, self.value = (z[k] for k in ("roots", "feature", "threshold", "left", "right", "value"))

    def predict(self, feats: Dict[str, float]) -> Dict[int, float]:
        """Probability of every state: mean of the class shares in the leaf of every tree."""
        x = np.array([feats[n] for n in self.features], np.float32)
        node = self.roots.copy()
        while True:
            inner = self.left[node] >= 0
            if not inner.any():
                break
            n = node[inner]
            node[inner] = np.where(x[self.feature[n]] <= self.threshold[n], self.left[n], self.right[n])
        return dict(zip(self.classes, self.value[node].mean(axis=0).tolist()))


def load_model(path: Path) -> Optional[Forest]:
    try:
        return Forest(path)
    except (OSError, KeyError, ValueError) as ex:
        print(f"[model] {path} cannot be read ({ex}); using the engagement-threshold fallback")
        return None


# ----------------------------------------------------------------------------- streaming estimator
@dataclass
class Decision:
    t: float
    raw_state: Optional[int]          # per-window prediction (None if window unusable)
    state: Optional[int]              # debounced state used for control
    confidence: float
    quality: str                      # ok | flat | rail | motion
    engagement: float = float("nan")   # log10 beta/(alpha+theta)
    signal_lost: bool = False         # too many unusable windows in a row
    proba: Dict[int, float] = field(default_factory=dict)


class StateEstimator:
    """Feed samples with `push`; get one `Decision` per hop.

    Safety-relevant behaviour:
      * unusable windows never produce a state (no guessing on artefacts),
      * a new state must win `confirm` consecutive windows with confidence >= `min_conf`,
      * `lost_after` consecutive unusable windows -> `signal_lost=True` (supervisor goes fail-safe).
    """

    def __init__(self, fs: float, model: Optional[Forest] = None, win_s: float = WINDOW_S, hop_s: float = HOP_S,
                 confirm: int = 3, min_conf: float = 0.5, lost_after: int = 5):
        self.fs, self.model = fs, model
        self.w, self.h = int(round(win_s * fs)), max(1, int(round(hop_s * fs)))
        self.buf: Deque[float] = deque(maxlen=self.w)
        self._since_hop = 0
        self._n = 0
        self.confirm, self.min_conf, self.lost_after = confirm, min_conf, lost_after
        self._cand: Optional[int] = None
        self._cand_n = 0
        self.state: Optional[int] = None
        self._bad = 0

    def _predict(self, feats: Dict[str, float]):
        if self.model is not None:
            proba = self.model.predict(feats)
            s = max(proba, key=proba.get)
            return s, proba[s], proba
        # fallback: thresholds on engagement index (no model file available)
        e = feats["log_engagement"]
        lo, hi = -0.7, -0.3
        s = SLEEPY if e < lo else (RELAXED if e < hi else FOCUSED)
        return s, 0.6, {s: 0.6}

    def push(self, samples) -> List[Decision]:
        out: List[Decision] = []
        for v in np.atleast_1d(samples):
            self.buf.append(float(v))
            self._n += 1
            self._since_hop += 1
            if len(self.buf) == self.w and self._since_hop >= self.h:
                self._since_hop = 0
                out.append(self._decide())
        return out

    def _decide(self) -> Decision:
        w = np.fromiter(self.buf, float)
        t = self._n / self.fs
        q = window_quality(w)
        if not q.ok:
            self._bad += 1
            self._cand, self._cand_n = None, 0
            lost = self._bad >= self.lost_after
            if lost:
                self.state = None          # V9: after a dropout the old state is forgotten; a new command needs `confirm` fresh windows
            return Decision(t, None, self.state, 0.0, q.reason, signal_lost=lost)
        self._bad = 0
        feats = window_features(w, self.fs)
        s, conf, proba = self._predict(feats)
        if conf >= self.min_conf:
            if s == self.state:
                self._cand, self._cand_n = None, 0
            elif s == self._cand:
                self._cand_n += 1
                if self._cand_n >= self.confirm:
                    self.state, self._cand, self._cand_n = s, None, 0
            else:
                self._cand, self._cand_n = s, 1
                if self.state is None:     # first decision: accept after `confirm` windows too
                    pass
            if self.state is None and self._cand_n >= self.confirm:
                self.state = s
        return Decision(t, s, self.state, conf, "ok", feats["log_engagement"], False, proba)
