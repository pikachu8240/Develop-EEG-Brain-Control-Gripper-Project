"""Run report: metrics, acceptance checks and the PDF file. ESP32 link: parsing of the lines sent by the board."""
import os
import sys
from collections import deque

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "software"), os.path.join(HERE, "..")]

from eegbio.config import FOCUSED  # noqa: E402
from eegbio.hands import exoskeleton, prosthetic_hand  # noqa: E402
from eegbio.report import build_report, checks, run_metrics  # noqa: E402
from eegbio.simulation import simulate  # noqa: E402
from eegbio.states import Decision  # noqa: E402


def run(p, estop=((9.0, 12.0),), t_end=12.0):
    dec = [Decision(t, FOCUSED, FOCUSED, 0.99, "ok") for t in np.arange(1.0, t_end, 1.0)]
    r = simulate(p, t_end, dec, estop=estop)
    return r, run_metrics(r["t"], r["closure"], r["grip"], r["tip_force"], r["rod_force"], list(r["mode"]), p.N_limit, p.F0)


@pytest.mark.parametrize("make", [exoskeleton, prosthetic_hand])
def test_metrics_and_checks(make):
    p = make()
    r, m = run(p)
    assert m["grasps"] == 1 and len(m["release"]) == 1 and m["release"][0][0] == "E-STOP"
    assert m["peak_F"] == pytest.approx(r["tip_force"].max())
    assert [c[3] for c in checks(m)] == ["PASS"] * 4


def test_check_fails_when_the_hand_still_holds():
    _, m = run(exoskeleton(), estop=())
    assert dict((c[0], c[3]) for c in checks(m))["Hand state at the end of the run"] == "FAIL"


def test_pdf(tmp_path):
    p = prosthetic_hand()
    r, _ = run(p)
    d = dict(t=r["t"], q=r["closure"], ref=r["closure"], F=r["grip"], N=r["tip_force"], P=r["rod_force"], S=r["s"], V=r["V"], U=r["u"], mode=list(r["mode"]), state=["Focused"] * len(r["t"]),
             eeg=np.zeros(0), fs=37.0, control="EEG", report_no="RR-TEST", date="-", title="Test", institution=["A", "B", "C"], logos=[], color="#0d9488", device="Prosthetic hand", source="-",
             recording="-", operator="", subject="", reviewer="", notes="a < b & c", version="-", gains="-", emg_on=.2, emg_off=.12, actuators=p.actuators, stroke=p.stroke, force_limit=p.N_limit,
             force_stall=p.F0, views=None, events=[(1.0, "supervisor mode: GRASP")], conditions="Normal")
    f = tmp_path / "r.pdf"
    build_report(f, d)
    assert f.read_bytes().startswith(b"%PDF") and f.stat().st_size > 20_000


def test_board_lines():
    pytest.importorskip("PyQt5.QtWidgets", exc_type=ImportError)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from start_application import SerialSource
    sink = deque()
    s = SerialSource("-", 115200, sink)
    for i in range(70):
        s.parse(f"{4000 * i},{8000 + i}")
    assert len(sink) == 10 and sink[-1] == pytest.approx((8000 + 67) * 0.125e-3)       # mean of the last 5 samples, every 7th sample
    s.parse("#S,12.50,GRASP,1,0.93,1.00,2.00,3.00,0.10,0.20,0.30,11.8")
    assert s.status["pos"] == [1.0, 2.0, 3.0] and s.status["force"] == [0.1, 0.2, 0.3] and s.status["battery"] == 11.8 and s.status["mode"] == "GRASP"
    s.parse("#S,12.50,GRASP,1")                                                       # cut line: ignored
    s.parse("# saved")
    assert s.status["battery"] == 11.8 and list(s.messages) == ["saved"]
