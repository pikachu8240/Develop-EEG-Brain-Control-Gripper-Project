"""Mental-state estimation: dataset construction, (pseudo-)labelling, classifier, streaming estimator.

HONESTY NOTE (also in the report): the 2026-12-02 recordings carry no ground-truth labels.
`pseudo_label` therefore groups windows with unsupervised clustering and names the clusters by their
EEG engagement index  log10 beta / (alpha + theta).  Accuracy figures computed against these labels measure
self-consistency, NOT clinical validity.  Real labels can be supplied with a labels CSV (see
09_Data/labels_template.csv) and `train_classifier.py --labels`.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Deque, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from .config import FOCUSED, HOP_S, RELAXED, SLEEPY, STATE_NAMES, WINDOW_S
from .features import FEATURE_NAMES, window_features, window_slices
from .io import Recording
from .preprocess import window_quality

# The model uses every scale-free feature
MODEL_FEATURES = list(FEATURE_NAMES)


# ----------------------------------------------------------------------------- dataset
def legacy_rule_state(w: np.ndarray) -> int:
    """The ORIGINAL project's voltage-threshold rule (kept as a baseline for comparison)."""
    f19, f17, pk = float(np.mean(w > 1.9)), float(np.mean(w > 1.7)), float(np.max(w))
    if f19 >= 0.15 or (pk >= 2.0 and f19 >= 0.05):
        return FOCUSED
    if f17 >= 0.10:
        return RELAXED
    return SLEEPY


def build_feature_table(recs: List[Recording]) -> pd.DataFrame:
    rows = []
    for r in recs:
        for a, b in window_slices(r.n, r.fs):
            w = r.volts[a:b]
            q = window_quality(w)
            row = {"recording": r.name, "t_start_s": a / r.fs, "fs": r.fs, "quality": q.reason,
                   "legacy_rule": legacy_rule_state(w), "mean_v": float(w.mean())}
            row.update(window_features(w, r.fs) if q.ok else {k: np.nan for k in FEATURE_NAMES + ["log_rms"]})
            rows.append(row)
    return pd.DataFrame(rows)


def pseudo_label(df: pd.DataFrame, seed: int = 0) -> tuple[pd.Series, dict]:
    """Cluster usable windows into 3 groups, order them by mean engagement index."""
    good = df[df.quality == "ok"]
    X = good[MODEL_FEATURES].to_numpy()
    sc = StandardScaler().fit(X)
    km = KMeans(n_clusters=3, n_init=30, random_state=seed).fit(sc.transform(X))
    order = good.groupby(km.labels_)["log_engagement"].mean().sort_values().index.tolist()  # low -> high
    remap = {order[0]: SLEEPY, order[1]: RELAXED, order[2]: FOCUSED}
    labels = pd.Series(np.nan, index=df.index)
    labels.loc[good.index] = [remap[c] for c in km.labels_]
    eng = good["log_engagement"].to_numpy()
    info = {"log_engagement_mean_by_state": {STATE_NAMES[remap[c]]: float(good["log_engagement"][km.labels_ == c].mean()) for c in order},
            "engagement_thresholds": [float(np.quantile(eng[km.labels_ == order[0]], 0.9)),
                                      float(np.quantile(eng[km.labels_ == order[1]], 0.9))]}
    return labels, info


def labels_from_csv(df: pd.DataFrame, labels_csv: str | Path) -> pd.Series:
    """Ground-truth labels. CSV columns: recording,start_s,end_s,label (Relaxed|Focused|Sleepy)."""
    lab = pd.read_csv(labels_csv)
    inv = {v.lower(): k for k, v in STATE_NAMES.items()}
    out = pd.Series(np.nan, index=df.index)
    for _, r in lab.iterrows():
        m = (df.recording == r["recording"]) & (df.t_start_s >= r["start_s"]) & (df.t_start_s + WINDOW_S <= r["end_s"])
        out[m & (df.quality == "ok")] = inv[str(r["label"]).strip().lower()]
    return out


# ----------------------------------------------------------------------------- model bundle
def save_bundle(path: Path, model, meta: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": MODEL_FEATURES, "meta": meta}, path)


def load_bundle(path: Path) -> Optional[dict]:
    p = Path(path)
    if p.exists():
        try:
            return joblib.load(p)
        except Exception as ex:   # model pickled with another scikit-learn version -> rebuild it
            print(f"[model] could not load {p.name} ({type(ex).__name__}); retraining from 09_Data/processed/features.csv")
    return _retrain_bundle(p)


def _retrain_bundle(path: Path) -> Optional[dict]:
    """Rebuild the Random Forest with the installed scikit-learn (same settings as the original training)."""
    try:
        from sklearn.ensemble import RandomForestClassifier
        from .config import PROCESSED_DIR
        df = pd.read_csv(PROCESSED_DIR / "features.csv")
        d = df[(df.quality == "ok") & df.label.notna()]
        clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced",
                                     random_state=42, n_jobs=1)
        clf.fit(d[MODEL_FEATURES].to_numpy(), d.label.astype(int).to_numpy())
        bundle = {"model": clf, "features": MODEL_FEATURES, "meta": {"retrained": True}}
        try:
            joblib.dump(bundle, path)
        except Exception:
            pass
        return bundle
    except Exception as ex:
        print(f"[model] retraining failed ({ex}); using the engagement-threshold fallback")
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

    def __init__(self, fs: float, bundle: Optional[dict] = None, win_s: float = WINDOW_S, hop_s: float = HOP_S,
                 confirm: int = 3, min_conf: float = 0.5, lost_after: int = 5):
        self.fs, self.bundle = fs, bundle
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
        if self.bundle is not None:
            x = np.array([[feats[k] for k in self.bundle["features"]]])
            pr = self.bundle["model"].predict_proba(x)[0]
            cls = self.bundle["model"].classes_
            proba = {int(c): float(p) for c, p in zip(cls, pr)}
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
