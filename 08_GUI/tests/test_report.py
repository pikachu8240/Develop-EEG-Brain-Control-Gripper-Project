"""Run report: metrics, acceptance checks and the PDF file. Exported files. Board link: parsing of the lines sent by the board."""
import csv
import io
import os
import sys
from collections import deque

import numpy as np
import pytest
from openpyxl import load_workbook
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "software"), os.path.join(HERE, "..")]

from eegbio.config import FOCUSED  # noqa: E402
from eegbio.export import build_csv, build_image, build_xlsx  # noqa: E402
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


def run_data(p, control="EEG"):
    r, _ = run(p)
    return dict(t=r["t"], q=r["closure"], ref=r["closure"], F=r["grip"], N=r["tip_force"], P=r["rod_force"], S=r["s"], V=r["V"], U=r["u"], mode=list(r["mode"]), state=["Focused"] * len(r["t"]),
                eeg=np.zeros(0), fs=37.0, control=control, report_no="RR-TEST", date="-", title="Test", institution=["A", "B", "C"], logos=[logo(), logo()], color="#0d9488", device="Prosthetic hand",
                source="-", recording="-", operator="", subject="", reviewer="", notes="a < b & c", version="-", gains="-", emg_on=.2, emg_off=.12, actuators=p.actuators, stroke=p.stroke,
                force_limit=p.N_limit, force_stall=p.F0, views=None, events=[(1.0, "supervisor mode: GRASP")], conditions="Normal")


def logo() -> bytes:
    b = io.BytesIO()
    Image.new("RGBA", (300, 260), "teal").save(b, "PNG")
    return b.getvalue()


@pytest.mark.parametrize("make,control", [(exoskeleton, "EEG"), (prosthetic_hand, "EEG+EMG")])
def test_exported_files(tmp_path, make, control):
    d = run_data(make(), control)
    build_report(tmp_path / "r.pdf", d)
    assert (tmp_path / "r.pdf").read_bytes().startswith(b"%PDF") and (tmp_path / "r.pdf").stat().st_size > 20_000
    build_csv(tmp_path / "r.csv", d)
    rows = list(csv.reader(open(tmp_path / "r.csv", encoding="utf-8-sig", newline="")))
    head = next(i for i, r in enumerate(rows) if r and r[0] == "Time [s]")
    assert rows[0] == ["# A"] and len(rows) - head - 1 == len(d["t"]) and len(rows[head]) == 7 + 4 * len(d["actuators"])
    build_image(tmp_path / "r.png", d, dpi=100)
    assert Image.open(tmp_path / "r.png").size == (827, 1169)
    build_xlsx(tmp_path / "r.xlsx", d)
    wb = load_workbook(tmp_path / "r.xlsx")
    assert wb.sheetnames == ["Report", "Charts", "Data", "Events"]
    assert len(wb["Report"]._images) == 3 and len(wb["Charts"]._charts) == (4 if "EMG" in control else 3)
    assert wb["Data"].max_row == 8 + len(d["t"]) and wb["Data"]["A9"].value == pytest.approx(d["t"][0], abs=1e-3)


def test_board_lines():
    from eegbio.boards import BoardLink
    sink = deque()
    s = BoardLink("-", sink)
    for i in range(70):
        s.parse(f"{4000 * i},{8000 + i}")
    assert len(sink) == 10 and sink[-1] == pytest.approx((8000 + 67) * 0.125e-3)       # mean of the last 5 samples, every 7th sample
    s.parse("#S,12.50,GRASP,1,0.93,1.00,2.00,3.00,0.10,0.20,0.30,11.8")
    assert s.status["pos"] == [1.0, 2.0, 3.0] and s.status["force"] == [0.1, 0.2, 0.3] and s.status["battery"] == 11.8 and s.status["mode"] == "GRASP"
    s.parse("#S,12.50,GRASP,1")                                                       # cut line: ignored
    s.parse("#E,812,0.43")
    assert s.emg[-1][1:] == (812.0, 0.43)
    s.parse("#ID,ATMEGA328P,1,EMG,2.0,TEST")
    assert s.identity == {"board": "ATMEGA328P", "case": 1, "signal": "EMG", "version": "2.0", "test": True}
    s.parse("#S,3.00,SIGNAL-ONLY,0,0.50,11.9")                                        # board without motors
    assert s.status["pos"] == [] and s.status["battery"] == 11.9
    s.parse("# saved")
    assert list(s.messages) == ["saved"]
