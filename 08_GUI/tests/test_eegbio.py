"""Unit tests for the eegbio package (no hardware, no GUI needed).

Run from 08_GUI:   python -m pytest tests -q
"""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "software"))

from eegbio.controller import PID                      # noqa: E402
from eegbio.features import window_slices, window_features, FEATURE_NAMES  # noqa: E402
from eegbio.preprocess import alias_freq               # noqa: E402
from eegbio.simulation import step_metrics             # noqa: E402


def test_alias_freq_50hz_at_37hz_is_13hz():
    # 50 Hz mains sampled at ~37 Hz folds to 13 Hz (the reason the report needs a mains exclusion)
    assert alias_freq(50.0, 37.0) == pytest.approx(13.0)


def test_alias_freq_stays_in_nyquist_range():
    for f in np.linspace(0.5, 200, 50):
        a = alias_freq(f, 250.0)
        assert 0.0 <= a <= 125.0


def test_window_slices_count_and_bounds():
    fs, n = 100.0, 1000                                 # 10 s of data
    slices = list(window_slices(n, fs, win_s=3.0, hop_s=1.0))
    assert all(e - s == 300 for s, e in slices)
    assert slices[0][0] == 0
    assert slices[-1][1] <= n
    assert len(slices) == 8                             # starts 0..7 s, 3 s windows


def test_window_features_return_all_names_and_are_finite():
    fs = 250.0
    rng = np.random.default_rng(0)
    t = np.arange(int(3 * fs)) / fs
    x = 20e-6 * np.sin(2 * np.pi * 10 * t) + 5e-6 * rng.standard_normal(t.size)
    feats = window_features(x, fs)
    assert set(FEATURE_NAMES) <= set(feats)
    assert all(np.isfinite(feats[k]) for k in FEATURE_NAMES)


def test_relative_alpha_dominates_for_10hz_tone():
    fs = 250.0
    t = np.arange(int(3 * fs)) / fs
    x = np.sin(2 * np.pi * 10 * t)
    feats = window_features(x, fs)
    assert feats["rel_alpha"] > feats["rel_delta"]
    assert feats["rel_alpha"] > feats["rel_beta"]


def test_pid_output_is_saturated():
    pid = PID(kp=100.0, ki=0.0, kd=0.0, dt=0.001, u_max=0.6)
    u = pid.update(r=1.0, y=0.0)
    assert abs(u) <= 0.6 + 1e-9


def test_pid_integral_removes_offset_inside_integral_zone():
    # The integrator only works inside i_zone (0.10 rad), so use a small setpoint.
    # Proportional-only control would leave an offset of r*kp/(1+kp); the integral removes it.
    pid = PID(kp=2.0, ki=1.0, kd=0.0, dt=0.01, u_max=10.0)
    y = 0.0
    for _ in range(4000):
        u = pid.update(r=0.05, y=y)
        y += 0.01 * (u - y)          # simple first-order plant
    assert abs(0.05 - y) < 0.005


def test_step_metrics_on_ideal_step_has_no_overshoot():
    t = np.linspace(0, 5, 5001)
    y = 0.4 * (1 - np.exp(-t / 0.5))
    m = step_metrics(t, y, r=0.4)
    assert m["overshoot_pct"] == pytest.approx(0.0, abs=1e-6)
    assert m["rise_time_s"] == pytest.approx(0.5 * np.log(9), rel=0.02)
