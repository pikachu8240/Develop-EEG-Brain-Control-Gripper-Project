"""Makes the model file of the application from the recordings. The application itself does not need this file.

    pip install scikit-learn pandas
    python -m eegbio.training                (in 08_GUI/software)

The recordings carry no ground-truth labels. `pseudo_label` groups the windows with unsupervised clustering and names the clusters by
their EEG engagement index log10 beta / (alpha + theta). Real labels can be given with 09_Data/labels_template.csv.
"""
from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from .config import FOCUSED, MODEL_PATH, PROCESSED_DIR, RELAXED, SLEEPY, STATE_NAMES, WINDOW_S
from .features import FEATURE_NAMES, window_features, window_slices
from .io import Recording
from .preprocess import window_quality

MODEL_FEATURES = list(FEATURE_NAMES)      # every scale-free feature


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


# ----------------------------------------------------------------------------- model
def train(table: pd.DataFrame) -> RandomForestClassifier:
    d = table[(table.quality == "ok") & table.label.notna()]
    clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=42, n_jobs=1)
    return clf.fit(d[MODEL_FEATURES].to_numpy(), d.label.astype(int).to_numpy())


def save_model(path: Path, clf: RandomForestClassifier) -> None:
    """All trees in one set of arrays; the node numbers of a tree are moved by the number of nodes before it."""
    trees = [e.tree_ for e in clf.estimators_]
    first = np.cumsum([0] + [t.node_count for t in trees])
    link = lambda name: np.concatenate([np.where(getattr(t, name) >= 0, getattr(t, name) + a, -1) for t, a in zip(trees, first)]).astype(np.int32)      # noqa: E731
    value = np.concatenate([t.value[:, 0, :] for t in trees])
    np.savez_compressed(path, features=np.array(MODEL_FEATURES), classes=clf.classes_, roots=first[:-1].astype(np.int32), left=link("children_left"),
                        right=link("children_right"), feature=np.concatenate([t.feature for t in trees]).astype(np.int16),
                        threshold=np.concatenate([t.threshold for t in trees]), value=(value / value.sum(axis=1, keepdims=True)).astype(np.float32))


if __name__ == "__main__":
    save_model(MODEL_PATH, train(pd.read_csv(PROCESSED_DIR / "features.csv")))
    print("written:", MODEL_PATH)
