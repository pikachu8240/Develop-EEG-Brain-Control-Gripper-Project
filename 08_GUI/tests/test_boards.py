"""Boards without hardware: a pseudo-terminal plays the board, the window must find it and start by itself."""
import os
import sys
import threading
import time

import pytest

pty = pytest.importorskip("pty")                                     # not on Windows
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "software"), os.path.join(HERE, "..")]
pytest.importorskip("PyQt5")

import start_application as A  # noqa: E402
from eegbio import boards  # noqa: E402
from test_gui import app, win  # noqa: E402,F401


class FakeBoard(threading.Thread):
    """Answers "id" and streams EEG (250/s) or EMG (50/s) and the status."""

    def __init__(self, name, case, signal, actuators, source="TEST", silent=False):
        super().__init__(daemon=True)
        self.fd, slave = pty.openpty()
        self.port = os.ttyname(slave)
        self.id, self.signal, self.n, self.silent = f"#ID,{name},{case},{signal},2.0,{source}\r\n", signal, actuators, silent
        self.u, self.mode, self.seen, self.go = 0.0, "OPEN", [], True
        self.start()

    def run(self):
        t0, k, buf = time.time(), 0, b""
        os.set_blocking(self.fd, False)
        while self.go:
            try:
                buf += os.read(self.fd, 200)
            except (BlockingIOError, OSError):
                pass
            *lines, buf = buf.split(b"\n")
            for q in lines:
                self.seen.append(q.decode())
                if q == b"id" and not self.silent:
                    self.write(self.id)
                if q.startswith(b"signal "):
                    self.signal = q.split()[1].decode().upper()
                self.mode = {b"estop": "E-STOP", b"run": "OPEN"}.get(q, self.mode)
            while not self.silent and k < (time.time() - t0) * 250:
                k += 1
                if self.signal == "EEG":
                    self.write(f"{k * 4000},{13200 + 200 * (k % 25 > 12)}\r\n")
                elif k % 5 == 0:
                    self.write(f"#E,{int(1000 * self.u)},{self.u:.2f}\r\n")
                if k % 50 == 0:
                    self.write(f"#S,{k / 250:.1f},{self.mode},0,0.9,{'1.0,' * self.n}{'0.5,' * self.n}12.1\r\n")
            time.sleep(0.004)

    def write(self, s):
        try:
            os.write(self.fd, s.encode())
        except (BlockingIOError, OSError):
            pass

    def unplug(self):
        self.go = False
        self.join()
        os.close(self.fd)


def spin(w, seconds, until=lambda: False):
    """Real time, because the board runs in real time."""
    t0 = time.time()
    while time.time() - t0 < seconds and not until():
        w._tick()
        w._scan()
        time.sleep(A.TICK_MS / 1000)
    return until()


@pytest.fixture()
def plug(win):                                                       # noqa: F811
    win.watch.stop_ev.set()
    win.scan_timer.stop()
    win.watch.join()
    used = []

    def go(kind, *a, **k):
        b = FakeBoard(*a, **k)
        used.append(b)
        win.watch.found = [(b.port, f"test board ({b.port})", (kind,))]
        return b
    yield go
    win.watch.found = []
    win.disconnect_board()
    for b in used:
        if b.go:
            b.unplug()


def test_eeg_board_starts_the_run_by_itself(win, plug):              # noqa: F811
    plug("uno", "ATMEGA328P", 1, "EEG", 3)
    assert win.stack.currentWidget() is win.welcome
    assert spin(win, 6, lambda: win.running)
    assert win.stack.currentWidget() is win.gui_page and win.case == 1 and win._control() == "EEG" and win.cmb_src.currentIndex() == 2
    assert spin(win, 6, lambda: win.eng.last is not None)            # a full window of 3 s reached the classifier
    assert 30 < len(win.eeg_full) / win.eng.t < 40                   # 250 / 7 values per second
    assert "test signal" in win.chip.text()
    win.tabs.setCurrentIndex(2)
    spin(win, .5)
    assert win.tab_board.rowCount() == 3


def test_emg_board_closes_the_hand_and_unplugging_opens_it(win, plug):       # noqa: F811
    b = plug("mega", "MEGA2560", 2, "EMG", 5, source="SENSOR")
    assert spin(win, 6, lambda: win.running)
    assert win.case == 2 and win._control() == "EMG" and win.sl_emg.isHidden()
    b.u = 0.8
    assert spin(win, 5, lambda: win.eng.closing == 100.0)
    data = win._run_data()
    assert data["emg_real"] and data["recording"] == f"Arduino Mega 2560 on {b.port}, sensor"
    b.unplug()
    win.watch.found = []
    assert spin(win, 6, lambda: win.eng.mode == "WATCHDOG" and win.eng.closing < 5)
    assert win.link is None


def test_estop_works_in_both_directions(win, plug):                  # noqa: F811
    b = plug("esp32", "ESP32", 1, "EEG", 3)
    assert spin(win, 6, lambda: win.running)
    b.mode = "E-STOP"                                                # button of the board
    assert spin(win, 3, lambda: win.btn_estop.isChecked())
    b.mode = "OPEN"
    assert spin(win, 3, lambda: not win.btn_estop.isChecked())
    win.btn_estop.click()                                            # button of the program
    assert spin(win, 2, lambda: "estop" in b.seen)
    win.btn_estop.click()
    assert spin(win, 2, lambda: b.seen[-1] == "run")
    spin(win, 1.5)
    assert not win.btn_estop.isChecked()


def test_program_for_every_board_follows_the_signal(win, plug):      # noqa: F811
    b = plug("other", "OTHER", 0, "EEG", 0)
    win._go_gui(2)
    win.cmb_ctl.setCurrentIndex(A.SOURCES.index("EMG"))
    win.running = False
    assert spin(win, 6, lambda: win.running and win.cmb_src.currentIndex() == 2)
    assert win.case == 2 and b.signal == "EMG"
    win.cmb_ctl.setCurrentIndex(A.SOURCES.index("EEG"))
    assert spin(win, 2, lambda: b.signal == "EEG")


def test_a_running_demo_is_not_interrupted(win, plug):               # noqa: F811
    win._go_demo(2)
    plug("uno", "ATMEGA328P", 1, "EEG", 3)
    spin(win, 3)
    assert win.link_ready and win.case == 2 and win.cmb_src.currentIndex() == 1
    win.cmb_src.setCurrentIndex(2)
    win._start()
    assert win.running


def test_board_without_the_program_opens_the_installer(win, plug, monkeypatch):    # noqa: F811
    plug("nano", "?", 1, "EEG", 3, silent=True)
    spin(win, 1, lambda: win.link is not None)
    win._link_t -= 14
    calls = []
    monkeypatch.setattr(win, "_board_dialog", lambda: calls.append(1))
    spin(win, .5)
    assert calls == [1] and win._board_text[0] == "bad"


def test_installer_window(win, plug, monkeypatch, tmp_path):         # noqa: F811
    b = plug("nano", "ATMEGA328P", 1, "EMG", 3)
    done = []
    monkeypatch.setattr(A, "install", lambda *a: (a[-1](0.5), done.append(a[:4])))
    d = A.BoardDialog(win)
    d.port.setCurrentIndex(d.port.findData(b.port))
    d.board.setCurrentIndex(d.board.findData("nano"))
    d.signal.setCurrentIndex(1)
    d._install()
    for _ in range(30):
        time.sleep(.02)
        d._poll() if d.timer.isActive() else None
    assert done == [(b.port, "nano", 1, "EMG")] and win.link is not None and not win.board_hold
    d._save(tmp_path)
    assert (tmp_path / "Case1_EMG_Arduino" / "Case1_EMG_Arduino.ino").is_file()
    d.board.setCurrentIndex(d.board.findData("other"))
    assert not d.b_go.isEnabled()
    d.close()


def test_every_program_file_is_there():
    for board in ("esp32", "uno", "mega"):
        for case in (1, 2):
            for q in ("EEG", "EMG"):
                f = boards.FIRMWARE_DIR / board / f"Case{case}_{q}.{'bin' if board == 'esp32' else 'hex'}"
                data = f.read_bytes() if board == "esp32" else boards.read_hex(f)
                assert len(data) > 5000
                assert (A.sketch_of(board, case, q) / (A.sketch_of(board, case, q).name + ".ino")).is_file()
                if board == "uno":
                    assert len(data) <= 32256
