"""Live test on the own body: a pseudo-terminal plays a board with a sensor, the steps must run by themselves."""
import time

from test_boards import A, FakeBoard, app, plug, spin, win  # noqa: F401
from eegbio import body


class SensorBoard(FakeBoard):
    """Sends the test signal until the application asks for the sensor, then the "muscle" u."""

    def run(self):
        real_write = self.write

        def write(s):
            if s.startswith("#ID") and "test off" in self.seen:
                s = s.replace(",TEST", ",SENSOR")
            real_write(s)
        self.write = write
        self.asked = False
        import threading

        def answer():
            while self.go:
                if not self.asked and "test off" in self.seen:
                    self.asked = True
                    write(self.id)
                time.sleep(0.02)
        threading.Thread(target=answer, daemon=True).start()
        super().run()


def calibrate(w, b):
    """The person follows the text: relaxed, then contracting."""
    assert spin(w, 8, lambda: w.tune is not None)
    b.u = 0.04 + 0.1
    assert spin(w, 12, lambda: w.tune is None or w.tune["t"] > w.TUNE_S)
    b.u = 1.5
    assert spin(w, 12, lambda: w.tune is None)


def test_emg_on_the_body_moves_the_hand(win, plug):                  # noqa: F811
    win.start_body(2, "EMG")
    assert win.body.step == "wait" and win.case == 2 and win._control() == "EMG" and win.cmb_src.currentIndex() == 2 and not win.running
    b = SensorBoard("MEGA2560", 2, "EMG", 5)
    plug("mega", "MEGA2560", 2, "EMG", 5).unplug()                    # the plain board is replaced by one with a sensor
    win.watch.found = [(b.port, f"test board ({b.port})", ("mega",))]
    calibrate(win, b)
    assert "test off" in b.seen and win.tune_ok and win.body.step == "live"
    assert any(q.startswith("set cal ") for q in b.seen)
    b.u = 1.5
    assert spin(win, 6, lambda: win.eng.closing > 60)
    b.u = 0.0                                                       # relaxed (this board does not use the new calibration itself)
    assert spin(win, 8, lambda: win.eng.closing < 5)
    b.u = 1.5
    assert spin(win, 6, lambda: win.eng.closing > 60)                 # and again: it is live
    assert win.tabs.currentIndex() == 0 and win.body.banner.isVisibleTo(win.gui_page)
    b.unplug()
    win.watch.found = []
    assert spin(win, 6, lambda: win.body.step == "wait")
    win.watch.found = []


def test_body_mode_ends_when_the_person_stops(win, plug):            # noqa: F811
    win.start_body(1, "EEG")
    b = plug("uno", "ATMEGA328P", 1, "EEG", 3, source="SENSOR")
    assert spin(win, 8, lambda: win.body is not None and win.body.step == "live")
    assert win.running and win.case == 1 and win._control() == "EEG"
    win._stop()
    assert spin(win, 2, lambda: win.body is None)
    assert b.go


def test_dialog_returns_the_choice(win):                             # noqa: F811
    d = body.BodyDialog(win, "ar", 2, "EEG")
    assert d.case() == 2 and d.signal() == "EEG"


def test_board_for_every_signal_is_switched_and_calibrated(win, plug):   # noqa: F811
    win.start_body(1, "EMG")
    b = plug("uno", "ATMEGA328P", 0, "EEG", 0, source="SENSOR")
    assert spin(win, 8, lambda: win.tune is not None)
    assert "signal emg" in b.seen
    b.u = 0.14
    assert spin(win, 12, lambda: win.tune is None or win.tune["t"] > win.TUNE_S)
    b.u = 1.5
    assert spin(win, 12, lambda: win.body.step == "live")
    b.u = 1.4                                                        # close to the maximum of this person
    assert spin(win, 6, lambda: win.eng.closing > 60)
    b.u = 0.14
    assert spin(win, 8, lambda: win.eng.closing < 5)
