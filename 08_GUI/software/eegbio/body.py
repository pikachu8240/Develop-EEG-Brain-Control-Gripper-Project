"""Live test on the own body: one sensor on the person, the board on USB, and the hand on the screen follows.

The person chooses the device (case) and the sensor. The steps then run by themselves: wait for the board, install the
program for that choice if it has another one, switch the board from the test signal to the sensor, calibrate the
muscle (EMG: relax, then contract), and show the live signal with the 3D hand. Nothing is replayed from a recording.
"""
import time

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QButtonGroup, QDialog, QDialogButtonBox, QFrame, QGroupBox, QHBoxLayout, QLabel,
                             QPushButton, QRadioButton, QVBoxLayout)

TEXT = {
    "en": {
        "button": "Try it on my body", "title": "Live test with a sensor on your body", "device": "Device", "sensor": "Sensor on your body",
        "c1": "Case 1: hand exoskeleton", "c2": "Case 2: prosthetic hand",
        "emg": "EMG (muscle). Close your hand and the hand on the screen closes, relax and it opens.",
        "eeg": "EEG (brain). The hand follows the detected state (focus), a few seconds later. It does not read hand movement.",
        "how_emg": "Electrodes: on the forearm muscle that closes the fingers, reference on a bone near the elbow. MyoWare ENV output to the board's EMG pin (the page Boards shows it).",
        "how_eeg": "Electrodes and amplifier as on the page Boards: into the ADS1115 (ESP32, Uno, Nano, Mega) or the EEG pin (other boards).",
        "safe": "Safety: run the laptop on its battery, charger unplugged, while electrodes are on your skin. If real motors are connected they move with you, so keep the E-STOP at hand. This is a student project, not a medical device.",
        "go": "Start", "cancel": "Cancel", "again": "Calibrate again", "close": "Close live test",
        "s_wait": "1. Plug the board into USB. Everything else starts by itself.",
        "s_install": "Installing the program for this choice on the board ...",
        "s_sensor": "Switching the board from the test signal to your sensor ...",
        "s_wrong": "This board has no program for this choice and it cannot be installed by itself. Open the page Boards.",
        "s_fail": "The contraction was not clear. Check the electrodes, then press Calibrate again.",
        "s_live_emg": "LIVE from your muscle: close your hand, then relax. The hand on the screen follows.",
        "s_live_eeg": "LIVE from your head: concentrate, then relax. The hand follows the detected state after a few seconds.",
        "s_quiet": "No signal is arriving from the board. Check the cable and the sensor.",
    },
    "ar": {
        "button": "جرّب على جسمي", "title": "تجربة مباشرة بحساس على جسمك", "device": "الجهاز", "sensor": "الحساس اللي على جسمك",
        "c1": "الحالة 1: الهيكل الخارجي لليد", "c2": "الحالة 2: اليد الصناعية",
        "emg": "EMG (العضلة). اقفل إيدك فالإيد اللي على الشاشة تقفل، وارخيها فتفتح.",
        "eeg": "EEG (المخ). الإيد بتتبع الحالة المكتشفة (التركيز) بعد كام ثانية، ومبتقراش حركة الإيد.",
        "how_emg": "الأقطاب: على عضلة الساعد اللي بتقفل الصوابع، والمرجع على عظمة جنب الكوع. خرج ENV بتاع MyoWare على رجل الـ EMG في البوردة (صفحة البوردات بتوضحها).",
        "how_eeg": "الأقطاب والمكبر زي صفحة البوردات: على الـ ADS1115 (مع ESP32 و Uno و Nano و Mega) أو على رجل الـ EEG (باقي البوردات).",
        "safe": "الأمان: شغّل اللاب على البطارية من غير الشاحن طول ما الأقطاب على جلدك. لو فيه مواتير حقيقية متوصلة هتتحرك معاك، فخلي زرار الطوارئ جنبك. ده مشروع طلابي مش جهاز طبي.",
        "go": "ابدأ", "cancel": "إلغاء", "again": "عاير تاني", "close": "إنهاء التجربة المباشرة",
        "s_wait": "1. وصّل البوردة بالـ USB. الباقي بيبدأ لوحده.",
        "s_install": "بينزل على البوردة البرنامج المناسب لاختيارك ...",
        "s_sensor": "بيحوّل البوردة من إشارة الاختبار للحساس بتاعك ...",
        "s_wrong": "البوردة دي مفيهاش برنامج للاختيار ده ومينفعش ينزل لوحده. افتح صفحة البوردات.",
        "s_fail": "الانقباض مكانش واضح. راجع الأقطاب ودوس عاير تاني.",
        "s_live_emg": "مباشر من عضلتك: اقفل إيدك وبعدين ارخيها، والإيد اللي على الشاشة هتتحرك معاك.",
        "s_live_eeg": "مباشر من دماغك: ركّز وبعدين استرخي. الإيد بتتبع الحالة المكتشفة بعد كام ثانية.",
        "s_quiet": "مفيش إشارة جاية من البوردة. راجع الكابل والحساس.",
    },
}


class BodyDialog(QDialog):
    """Choose the device and the sensor."""

    def __init__(self, parent, lang: str, case: int = 1, signal: str = "EMG") -> None:
        super().__init__(parent)
        t = TEXT[lang]
        self.setWindowTitle(t["title"])
        self.setMinimumWidth(560)
        if lang == "ar":
            self.setLayoutDirection(Qt.RightToLeft)
        v = QVBoxLayout(self)

        def group(title, choices, chosen):
            box, grp = QGroupBox(title), QButtonGroup(self)
            lay = QVBoxLayout(box)
            for key, text in choices:
                r = QRadioButton(text)
                r.setChecked(key == chosen)
                r.setProperty("key", key)
                grp.addButton(r)
                lay.addWidget(r)
            v.addWidget(box)
            return grp

        self.g_case = group(t["device"], ((1, t["c1"]), (2, t["c2"])), case)
        self.g_sig = group(t["sensor"], (("EMG", t["emg"]), ("EEG", t["eeg"])), signal)
        self.how = QLabel()
        self.how.setWordWrap(True)
        v.addWidget(self.how)
        safe = QLabel(t["safe"])
        safe.setWordWrap(True)
        safe.setStyleSheet("background:#b45309; color:white; font-weight:700; border-radius:8px; padding:8px;")
        v.addWidget(safe)
        self.g_sig.buttonClicked.connect(lambda _=None: self.how.setText(t["how_" + self.signal().lower()]))
        self.how.setText(t["how_" + signal.lower()])
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(t["go"])
        buttons.button(QDialogButtonBox.Cancel).setText(t["cancel"])
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)

    def case(self) -> int:
        return self.g_case.checkedButton().property("key")

    def signal(self) -> str:
        return self.g_sig.checkedButton().property("key")


class BodyMode:
    """The steps of the live test, called once per tick of the main window. step: wait, install, wrong, sensor, calibrate, fail, live."""

    def __init__(self, win, case: int, signal: str, lang: str, sources: tuple, installable) -> None:
        self.win, self.case, self.signal, self.lang, self.sources = win, case, signal, lang, sources
        self.installable = installable                  # board type -> True when the application can install its program
        self.step, self.running_once, self.calibrated = "wait", False, False
        self._asked, self._tried = 0.0, None
        self.banner = QFrame(win.gui_page)
        self.banner.setObjectName("body")
        self.banner.setStyleSheet("QFrame#body{background:#1d4ed8; border-radius:10px;} QFrame#body QLabel{color:white; font-weight:700; font-size:15px;}"
                                  "QFrame#body QPushButton{background:white; color:#111827; border-radius:7px; padding:5px 12px; font-weight:700;}")
        h = QHBoxLayout(self.banner)
        h.setContentsMargins(14, 6, 8, 6)
        self.label = QLabel()
        self.label.setWordWrap(True)
        h.addWidget(self.label, 1)
        self.b_again = QPushButton(TEXT[lang]["again"])
        self.b_again.clicked.connect(self.again)
        self.b_close = QPushButton(TEXT[lang]["close"])
        self.b_close.clicked.connect(win.stop_body)
        h.addWidget(self.b_again)
        h.addWidget(self.b_close)
        win.gui_page.layout().insertWidget(1, self.banner)
        self.choose()
        self._say("s_wait")

    def choose(self) -> None:
        """The device, the signal and the source "board" on the screen."""
        w = self.win
        w._go_gui(self.case)
        if w._control() != self.signal:
            w.cmb_ctl.setCurrentIndex(self.sources.index(self.signal))
        if w.cmb_src.currentIndex() != 2:
            w.cmb_src.setCurrentIndex(2)
        w.tabs.setCurrentIndex(0)

    def close(self) -> None:
        self.win.tune = None
        self.banner.hide()
        self.banner.deleteLater()

    def again(self) -> None:
        self.calibrated, self.win.tune = False, None
        self.step = "sensor"

    def _say(self, key: str, text: str = "") -> None:
        self.label.setText(text or TEXT[self.lang][key])
        self.b_again.setVisible(self.signal == "EMG" and key in ("s_fail", "s_live_emg"))

    def tick(self) -> bool:
        """False when the person went on to something else (other device, signal, source, demo or Stop)."""
        w = self.win
        if self.running_once and (w.case != self.case or w._control() != self.signal or w.cmb_src.currentIndex() != 2 or w.stopped or w.demo):
            return False
        if w.job is not None:
            self.step = "install"
            self._say("s_install")
            return True
        if w.link is None or not w.link_ready:
            if self.step in ("calibrate", "live", "fail"):
                w.tune = None
            self.step, self.running_once = "wait", False
            self._say("s_wait")
            return True
        who = w.link.identity
        if who.get("case") == 0:                                        # the program for every board sends what is asked
            if who.get("signal") != self.signal:
                w.link.send("signal " + self.signal.lower())
                who["signal"] = self.signal
        elif who.get("case") != self.case or who.get("signal") != self.signal:
            port = w.link.port
            kind = w.board_type(port)
            if self._tried != port and self.installable(kind):
                self._tried = port
                w.auto_install(port, kind)
            else:
                self.step = "wrong"
                self._say("s_wrong")
            return True
        if not self.running_once:
            self.choose()                                               # a board that was just plugged in may have changed the screen
        if who.get("test", True):
            self.step = "sensor"
            if time.monotonic() - self._asked > 1.0:
                self._asked = time.monotonic()
                w.link.send("test off")
            self._say("s_sensor")
            return True
        if not (w.running or w.paused):
            w._start()
        self.running_once = True
        if self.signal == "EMG" and not self.calibrated:
            if self.step != "calibrate":
                self.step, w.tune_ok = "calibrate", None
                w.start_tune()
                w.tabs.setCurrentIndex(0)
                self._say("s_sensor")
            elif w.tune is not None:
                self._say("s_sensor", w.lbl_tune.text())
            else:
                self.calibrated = True
                self.step = "live" if w.tune_ok else "fail"
            return True
        if self.step != "fail":
            self.step = "live"
        quiet = self.signal == "EMG" and not w.eng.sim.emg_connected
        self._say("s_fail" if self.step == "fail" else "s_quiet" if quiet else "s_live_" + self.signal.lower())
        return True
