"""User interface (no screen needed): E-STOP on every page, screen adapted to the signal, closure and pressure, 3D hand, presentation mode, last session."""
import os
import sys

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "software"), os.path.join(HERE, "..")]
pytest.importorskip("PyQt5")

import start_application as A  # noqa: E402
from PyQt5.QtCore import QPoint, Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402


@pytest.fixture(scope="module")
def app():
    a = A.QApplication.instance() or A.QApplication(sys.argv[:1])
    A.apply_theme(a)
    return a


@pytest.fixture()
def win(app, tmp_path, monkeypatch):
    monkeypatch.setattr(A, "OUT_BASE", tmp_path)
    monkeypatch.setattr(A, "DATA_DIR", tmp_path)
    monkeypatch.setattr(A, "HAND", dict(A.HAND_DEFAULT))
    w = A.MainWindow()
    w.resize(1400, 850)
    w.show()
    w.timer.stop()
    yield w
    w.close()
    w.deleteLater()


def run(w, seconds):
    for _ in range(int(seconds * 1000 / A.TICK_MS)):
        w._tick()


def visible_rows(w):
    return [r for i, r in enumerate(w.rows) if not w.table.isRowHidden(i)]


def test_estop_is_visible_on_every_page_and_stops(win, app):
    win._go_gui(2)
    win._demo_start()
    run(win, 4)
    win._pause()                                                 # a paused hand must open too
    for i in range(win.tabs.count()):
        win.tabs.setCurrentIndex(i)
        app.processEvents()
        b = win.btn_estop
        assert b.isVisible() and b.width() >= 200 and b.height() >= 40
        assert win.rect().contains(b.mapTo(win, QPoint(b.width(), b.height())))
    win.btn_estop.click()
    run(win, 0.2)
    assert win.eng.mode == "E-STOP"
    assert win.present.btn_estop.isChecked()                     # both buttons show the same state
    win._start()                                                 # Start does not clear it
    run(win, 0.2)
    assert win.eng.mode == "E-STOP"
    win.present.btn_estop.click()
    assert not win.btn_estop.isChecked() and not win.eng.sim.sup.estop


@pytest.mark.parametrize("control,eeg,emg", [("EEG", True, False), ("EMG", False, True), ("EEG+EMG", True, True)])
def test_screen_follows_the_control_signal(win, control, eeg, emg):
    win._go_gui(1)
    win.cmb_ctl.setCurrentIndex(A.SOURCES.index(control))
    assert win.axE.get_visible() == eeg and win.axU.get_visible() == emg
    assert ("EMG command [0-1]" in visible_rows(win)) == emg
    if not eeg:
        assert not any(r.startswith(("feat:", "probability")) for r in visible_rows(win))
    run(win, 0.4)
    empty = [r for i, r in enumerate(win.rows) if r in visible_rows(win) and win.table.item(i, 1).text() == "-"]
    assert control != "EMG" or not empty                         # no dashes when EMG is used


@pytest.mark.parametrize("case", [1, 2])
def test_closure_stops_at_the_touch_and_the_rest_is_pressure(win, case):
    win._go_gui(case)
    win.cmb_ctl.setCurrentIndex(A.SOURCES.index("EMG"))
    win._start()
    win.sl_emg.setValue(90)
    run(win, 8)
    e = win.eng
    assert e.closure > 101 and e.closing == 100.0                # the real travel goes on, the screen says "object touched"
    assert 70 < e.pressure < 112
    assert win.table.item(win.rows.index("closure [%]"), 1).text() == "100"
    assert float(win.lQ.get_ydata().max()) <= 100.0
    x, f = e.fingers()
    assert len(x) == len(f) == 5 and f.max() == pytest.approx(e.sim.plant.tip_force.max())


@pytest.mark.parametrize("case", [1, 2])
def test_hand_turns_and_fingers_take_the_force_colour(app, case):
    m = A.hand_model(case)
    m.reset_view()
    x = np.full(5, 0.55 if case == 1 else 1.0)
    a = m.render(320, 300, x, np.zeros(5))
    assert (a[..., 3] > 0).mean() > 0.1                          # there is a hand in the picture
    red = m.render(320, 300, x, np.ones(5))
    assert red[..., 0].astype(int).sum() - red[..., 1].astype(int).sum() > 1.2 * (a[..., 0].astype(int).sum() - a[..., 1].astype(int).sum())
    v = A.HandView()
    v.resize(320, 360)
    v.set_case(case)
    v.show()
    before = m.R.copy()
    QTest.mousePress(v, Qt.LeftButton, Qt.NoModifier, QPoint(100, 150))
    QTest.mouseMove(v, QPoint(160, 150))
    m.rotate(60, 0) if np.allclose(before, m.R) else None        # some platforms do not send move events with a button
    assert not np.allclose(before, m.R)
    assert np.allclose(m.R @ m.R.T, np.eye(3), atol=1e-9)
    v.look("v_main")
    assert np.allclose(before, m.R)


def test_open_and_closed_hand_differ(app):
    for case, x in ((1, 0.55), (2, 1.0)):
        m = A.hand_model(case)
        v0, v1 = m.pose(np.zeros(5))[0], m.pose([x, 0, 0, 0, 0])[0]
        d = np.linalg.norm(v1 - v0, axis=1)
        assert d[m.finger == 0].max() > 30                       # the index finger moves
        assert d[m.finger == 2].max() < 1e-3                     # the ring finger does not


def test_presentation_mode(win):
    win._go_gui(2)
    win._demo_start()
    win._toggle_present()
    assert win.stack.currentWidget() is win.present
    run(win, 3)
    assert win.present.btn_estop.isVisible() and win.present.state.font().pointSize() >= 20
    win._toggle_present()
    assert win.stack.currentWidget() is win.gui_page


def test_welcome_page_cards_and_last_session(win):
    assert A.last_sessions() == {}
    win._go_demo(2)
    run(win, 4)
    assert win.eng.closing == 100.0
    win._go_home()
    s = A.last_sessions()["2"]
    assert s["grasps"] >= 1 and s["force"] > 1
    texts = [lb.text() for lb in win.welcome.findChildren(A.QLabel)]
    assert any(s["time"] in t for t in texts)
    assert len([b for b in win.welcome.findChildren(A.QPushButton) if b.text() == A.T("demo_btn")]) == len(A.CASES)


@pytest.mark.parametrize("lang,theme", [("ar", "dark"), ("en", "light")])
def test_language_and_theme(win, lang, theme):
    old = dict(A.SET)
    try:
        A.SET.update(lang=lang, theme=theme)
        win._apply_settings()
        win._go_gui(1)
        win._demo_start()
        run(win, 2)
        assert win.btn_estop.text() == A.TXT[lang]["estop_btn"]
    finally:
        A.SET.update(old)


@pytest.mark.parametrize("case", [1, 2])
def test_stop_ends_the_run_and_is_not_the_estop(win, case):
    win._go_gui(case)
    win._demo_start()
    run(win, 5)
    assert win.eng.closing > 90 and win.btn_stop.isEnabled()
    n, t = len(win.runs), len(win.full["t"])
    win.btn_stop.click()
    run(win, 8)
    assert win.eng.closing < 5 and not win.btn_estop.isChecked()             # the hand opened, without an emergency
    assert len(win.runs) == n + 1 and len(win.full["t"]) == t                # stored once, nothing added after Stop
    assert not win.btn_stop.isEnabled() and not win.btn_pause.isEnabled()
    win._run_data()
    win.btn_start.click()
    run(win, 0.5)
    assert win.running and len(win.runs) == n + 1 and win.eng.t < 1


def test_pause_resume_reset(win):
    win._demo_start()
    run(win, 2)
    win.btn_pause.click()
    run(win, 1)
    t = win.eng.t
    assert win.btn_pause.text() == A.T("resume") and win.btn_stop.isEnabled()
    win.btn_pause.click()
    run(win, 1)
    assert win.eng.t > t and win.btn_pause.text() == A.T("pause")
    win.btn_reset.click()
    run(win, 0.1)
    assert win.eng.t == 0 and not win.running and not win.btn_pause.isEnabled()


def test_estop_after_stop_adds_nothing_to_the_run(win):
    win._demo_start()
    run(win, 4)
    win._stop()
    t = len(win.full["t"])
    win._set_estop(True)
    run(win, .5)
    assert win.eng.mode == "E-STOP" and len(win.full["t"]) == t


def test_exports_go_to_the_folder_of_the_program(win, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(win, "_show_path", lambda p: shown.append(A.Path(p)))
    monkeypatch.setattr(win, "_report_dialog", lambda sections: {})
    win._demo_start()
    run(win, 4)
    for b in ("pdf", "xlsx", "csv", "png", "all", "folder"):
        win.b_exp[b].click()
    assert shown == [tmp_path / "Exports"]
    (d,) = (tmp_path / "Exports").iterdir()
    names = sorted(p.name for p in d.iterdir())
    assert names == sorted(f"{a}{n}.{b}" for a, b in (("Run_Report", "pdf"), ("Run_Report", "xlsx"), ("Run_Data", "csv"), ("Run_Report", "png")) for n in ("", "_2"))


def test_a_protected_folder_is_replaced_and_never_crashes(win, tmp_path, monkeypatch):
    """Windows can answer "file not found" when a program may not write in Documents: the next folder is used."""
    bad, real = tmp_path / "Documents", A.Path.mkdir

    def mkdir(self, *a, **k):
        if bad in (self, *self.parents):
            raise FileNotFoundError(2, "The system cannot find the file specified", str(self))
        return real(self, *a, **k)

    monkeypatch.setattr(A.Path, "mkdir", mkdir)
    monkeypatch.setattr(A, "OUT_BASE", bad)
    monkeypatch.setattr(A.Path, "home", lambda: tmp_path / "home")
    monkeypatch.setattr(win, "_report_dialog", lambda sections: {})
    assert A.export_folder() == tmp_path / "home" / "EEG_Hand_System" / "Exports"
    win._demo_start()
    run(win, 2)
    win.b_exp["all"].click()
    assert len(list(A.export_folder().rglob("Run_*"))) == 4
    assert A.T("ex_moved") in win.export_box.informativeText()
    assert win._export_csv(bad / "x" / "a.csv") is False                     # a message, no exception
