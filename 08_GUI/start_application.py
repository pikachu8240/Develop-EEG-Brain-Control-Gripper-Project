#!/usr/bin/env python3
"""
Hand exoskeleton and prosthetic hand controlled by EEG and EMG: the application.

    python start_application.py

Three data sources (left panel):
  1. Recorded EEG  - replays any CSV from 09_Data/raw_recordings (quality check, features, classifier, supervisor, PID, hand)
  2. Manual states - you press Relaxed / Focused / Sleepy / Signal lost yourself (no EEG needed)
  3. Board         - ESP32, Arduino Uno, Nano, Mega 2560 or another board on the USB cable. The program finds the board, reads its EEG or EMG
                     and starts by itself. The page Boards installs the program on the board, shows its state and calibrates it
The control signal is EEG, EMG (muscle slider or board) or both.
Every run can be stopped, given a test condition (weak battery, broken sensor, empty hand), compared with other runs and exported
as PDF, Excel, CSV and image with the logos of the university and the faculty.
F11 = presentation mode. Settings box: language (EN/AR), light/dark, font size.

All the logic lives in 08_GUI/software/eegbio; this file is only the user interface.
Needs: Python 3.10+ and the packages in 08_GUI/software/requirements.txt.
"""
from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

FROZEN = getattr(sys, "frozen", False)            # True inside the packaged .exe
HERE = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parent
ROOT = HERE if FROZEN else HERE.parent             # in the .exe all project folders are packed next to the program files
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else HERE              # folder of Application.exe
LOCAL = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "EEG_Hand_System"


def can_write(folder: Path) -> bool:
    """Really writes a small file. Windows can refuse a folder that looks normal (ransomware protection, read-only USB stick)."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / f"write_test_{os.getpid()}.tmp"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def first_writable(*folders) -> Path:
    return next((f for f in folders if can_write(f)), Path(tempfile.gettempdir()) / "EEG_Hand_System")


OUT_BASE = APP_DIR                                 # the folder "Exports" is made here
DATA_DIR = first_writable(LOCAL, Path.home() / "EEG_Hand_System") if FROZEN else HERE       # settings, last session and error log


def export_folder() -> Path:
    """The folder "Exports" next to the program. If Windows does not let the program write there: the home folder of the user, then its application data."""
    return first_writable(OUT_BASE / "Exports", Path.home() / "EEG_Hand_System" / "Exports", LOCAL / "Exports")


if FROZEN:
    os.environ["EEG_PROJECT_DIR"] = str(ROOT); os.environ["EEG_SOFTWARE_DIR"] = str(HERE / "software")
SOFTWARE = HERE / "software"
CODES = ROOT / "Codes"                              # programs of the boards for the Arduino IDE
sys.path.insert(0, str(SOFTWARE))

import matplotlib  # noqa: E402

matplotlib.use("Qt5Agg")
matplotlib.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7})
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from matplotlib.ticker import AutoLocator, ScalarFormatter  # noqa: E402
from PyQt5.QtCore import QSize, QPointF, QRectF, Qt, QTimer, QUrl  # noqa: E402
from PyQt5.QtGui import QColor, QDesktopServices, QFont, QIcon, QImage, QKeySequence, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap  # noqa: E402
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QMessageBox, QFrame, QGridLayout, QGroupBox,  # noqa: E402
                             QDialog, QDialogButtonBox, QPlainTextEdit, QSlider, QProgressBar, QTabWidget, QScrollArea, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton, QStatusBar, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget, QHeaderView, QStackedWidget, QSizePolicy, QShortcut, QAbstractItemView)

from eegbio import body as bodymode  # noqa: E402
from eegbio.icons import icon, pixmap  # noqa: E402
from eegbio import arabic  # noqa: E402
from eegbio import assistant  # noqa: E402
from eegbio.boards import BOARDS, CASE_BOARDS, FIRMWARE_OF, ID_NAMES, KIND_OF_ID, VERSION as FW_VERSION, BoardLink, detect, find_boards, install, is_drive, program_of  # noqa: E402
from eegbio.tuning import AutoSettings  # noqa: E402
from eegbio.config import MODEL_PATH, RAW_DIR, STATE_COLORS, STATE_NAMES  # noqa: E402
from eegbio.controller import SOURCES  # noqa: E402
from eegbio.emg import EmgController, EmgSensor  # noqa: E402
from eegbio.export import build_csv, build_image, build_xlsx  # noqa: E402
from eegbio.features import FEATURE_NAMES, window_features  # noqa: E402
from eegbio.io import load_recording  # noqa: E402
from eegbio.report import build_report, checks, run_metrics  # noqa: E402
from eegbio.results import FIGURES  # noqa: E402
from eegbio.hands import exoskeleton, prosthetic_hand  # noqa: E402
from eegbio.simulation import DT, HandSimulator  # noqa: E402
from eegbio.states import Decision, StateEstimator, load_model  # noqa: E402
from eegbio.view3d import FINGERS, Hand3D, force_color  # noqa: E402

PROJECT_TITLE = "EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand"
PROJECT_SUBTITLE = "A safety-supervised biomechatronic system: EEG acquisition, simulated EMG, state classification, control and musculoskeletal simulation"
# ---- editable project information (shown on the About tab) ----
INFO = {"University": "Benha University", "Faculty": "Faculty of Engineering", "Department": "Mechatronics Engineering",
        "Course": "Biomechatronics (MAM 433), Fall 2026-2027", "Supervisor": "Dr. Muhammed Gaafar",
        "Team": "Ahmed Essam Yahia Hallawa", "Date": "December 2026"}
INFO_AR = {"University": "جامعة بنها", "Faculty": "كلية الهندسة", "Department": "هندسة الميكاترونيات", "Course": "Biomechatronics (MAM 433) - الفصل الأول 2026-2027",
           "Supervisor": "د. محمد جعفر", "Team": "أحمد عصام يحيى حلاوة", "Date": "ديسمبر 2026"}

# ============================================================================== EDIT HERE: welcome page text
WELCOME_LINES_EN = [PROJECT_TITLE, "Benha University", "Faculty of Engineering", "Biomechatronics", "Biomechatronics Course (MAM 433)"]
WELCOME_LINES_AR = ["هيكل خارجي لليد ويد صناعية بالتحكم من إشارات المخ والعضلات", "جامعة بنها", "كلية الهندسة", "Biomechatronics", "مقرر Biomechatronics (MAM 433)"]
# user-visible settings (changed from the Settings box; applied immediately)
VERSION = "10.0"
SESSION = {"operator": "", "subject": "", "reviewer": INFO["Supervisor"], "notes": ""}      # printed in the PDF report
SET = {"lang": "en", "theme": "light", "font": 10, "hist": 30, "feats": True, "speed": 2, "auto_install": True}
# settings of the hand, changed on the page Boards, by the AI or by the assistant
HAND_DEFAULT = {"speed": 100, "force": 100, "on": 20, "off": 12, "hold": 250, "focus": 50, "rest_mv": 0.0, "max_mv": 0.0}
HAND = dict(HAND_DEFAULT)
HAND_RANGE = {"speed": (30, 115), "force": (30, 100), "on": (5, 60), "off": (2, 50), "hold": (150, 600), "focus": (40, 80), "rest_mv": (0, 3300), "max_mv": (0, 3300)}

TXT = {
    "en": {
        "start_app": "Start Application", "data_source": "Data source", "src0": "Recorded EEG (replay)", "src1": "Manual states (no EEG)", "src2": "Board (USB cable)",
        "browse": "Browse CSV...", "speed": "Speed", "run": "Run", "start": "Start", "pause": "Pause", "resume": "Resume",
        "reset": "Reset", "manual": "Manual states", "b_relaxed": "Relaxed  (open)", "b_focused": "Focused  (grasp)", "b_sleepy": "Sleepy  (release)",
        "b_lost": "Signal lost (electrode off)", "safety": "Safety", "estop": "E-STOP  (press to stop and open)", "drive": "Move the device",
        "settings": "Settings", "home": "Home", "apply": "Apply", "cancel": "Cancel", "hist": "Plot history (s)", "feats": "Show feature values", "speed_def": "Default replay speed", "language": "Language", "theme": "Theme", "light": "Light", "dark": "Dark", "fontsize": "Font size", "small": "Small", "medium": "Medium", "large": "Large",
        "back": "Back to start page", "value": "Value", "now": "Now", "live_eeg": "Live EEG signal", "ready": "Ready. Press Start.",
        "nofile": "No recording found - use Browse CSV...", "badcsv": "Could not read this CSV (empty or invalid).", "replaying": "Replaying {n} (fs = {fs:.1f} Hz, {d:.0f} s)",
        "manual_hint": "Manual mode: press a state button on the left.", "connecting": "Connecting to {p} ...", "rec_done": "Recording finished.", "serial_err": "Serial error: {e}",
        "live_n": "Live: {n} new samples", "badge": "EEG state:  {s}      |      mode:  {m}",
        "state_Relaxed": "Relaxed", "state_Focused": "Focused", "state_Sleepy": "Sleepy",
    },
    "ar": {
        "start_app": "ابدأ التطبيق", "data_source": "مصدر البيانات", "src0": "تسجيل EEG (إعادة تشغيل)", "src1": "حالات يدوية (بدون EEG)", "src2": "بوردة (كابل USB)",
        "browse": "اختيار ملف CSV...", "speed": "السرعة", "run": "تشغيل", "start": "ابدأ", "pause": "إيقاف مؤقت", "resume": "استئناف",
        "reset": "إعادة ضبط", "manual": "الحالات اليدوية", "b_relaxed": "مسترخي (فتح)", "b_focused": "مركز (قبض)", "b_sleepy": "نعسان (تحرير)",
        "b_lost": "فقد الإشارة (القطب مفصول)", "safety": "الأمان", "estop": "إيقاف طوارئ (افتح الجهاز)", "drive": "تحريك الجهاز",
        "settings": "الإعدادات", "home": "الرئيسية", "apply": "تطبيق", "cancel": "إلغاء", "hist": "مدة الرسم (ثانية)", "feats": "إظهار قيم الـ features", "speed_def": "سرعة التشغيل الافتراضية", "language": "اللغة", "theme": "المظهر", "light": "فاتح", "dark": "داكن", "fontsize": "حجم الخط", "small": "صغير", "medium": "متوسط", "large": "كبير",
        "back": "الرجوع للصفحة الرئيسية", "value": "القيمة", "now": "الآن", "live_eeg": "إشارة EEG المباشرة", "ready": "جاهز. اضغط ابدأ.",
        "nofile": "مفيش تسجيل - استخدم اختيار ملف CSV", "badcsv": "تعذر قراءة الملف (فاضي أو غير صالح).", "replaying": "جاري تشغيل {n} (معدل العينات {fs:.1f} Hz، {d:.0f} ثانية)",
        "manual_hint": "الوضع اليدوي: اضغط على زرار حالة من اليسار.", "connecting": "جاري الاتصال بـ {p} ...", "rec_done": "انتهى التسجيل.", "serial_err": "خطأ Serial: {e}",
        "live_n": "مباشر: {n} عينة جديدة", "badge": "حالة EEG:  {s}      |      الوضع:  {m}",
        "state_Relaxed": "مسترخي", "state_Focused": "مركز", "state_Sleepy": "نعسان",
        "row:source": "المصدر", "row:sampling rate fs [Hz]": "معدل العينات fs [Hz]", "row:window quality": "جودة النافذة", "row:probability Relaxed": "احتمال مسترخي",
        "row:probability Focused": "احتمال مركز", "row:probability Sleepy": "احتمال نعسان", "row:confidence": "الثقة", "row:supervisor mode": "وضع الـ Supervisor",
        "row:reference closure [%]": "الإغلاق المطلوب [%]", "row:closure [%]": "الإغلاق [%]", "row:grip force [N]": "قوة طرف الصباع [N]", "row:actuator force [N]": "قوة الموتور [N]",
        "row:EMG command [0-1]": "أمر الـ EMG [0-1]", "row:control signal": "إشارة التحكم" , "row:sim time [s]": "زمن المحاكاة [s]",
    },
}
TXT["en"].update({"demo": "Demo mode (auto scenario)", "console": "Event console", "tab_live": "Live", "tab_results": "Results", "tab_about": "About",
    "gauge_force": "Grip force", "gauge_q": "Closure", "control": "Control signal", "ctl_EEG": "EEG (brain)", "ctl_EMG": "EMG (muscle, simulated)", "ctl_EMG_board": "EMG (muscle, from the board)", "ctl_EEG+EMG": "EEG + EMG together", "effort": "Muscle contraction (EMG)", "emg_lost": "EMG electrode off", "quality": "Signal quality", "pid_live": "PID tuning (live)", "cad_view": "CAD view (pre-rendered pictures, chosen by the simulated closure)",
    "exported": "Exported to {p}", "demo_on": "Demo started (scenario of the selected control signal)", "pick_result": "Result figure",
    "about_txt": ("<h3>What this program does</h3><p>It runs the whole chain on your computer: EEG window &rarr; 13 features &rarr; Random Forest state (Relaxed, Focused, Sleepy), or EMG &rarr; close and open command &rarr; "
                  "supervisor (debounce, watchdog, E-STOP, force limit of every finger) &rarr; PID of every actuator &rarr; hand model &rarr; plots, gauges and a 3D hand.</p>"
                  "<h3>How to use it</h3><ol><li>Choose a device on the first page and press <b>Start</b>, or press <b>Demo</b> to let it run by itself.</li>"
                  "<li>Choose the control signal: EEG, EMG or both. For EMG, move the muscle slider.</li>"
                  "<li>With a board: connect the USB cable. The program finds the board and starts. The first time, press <b>Install the program</b> on the page <b>Boards</b>.</li>"
                  "<li>Use <b>Test conditions</b> to break a sensor, weaken the battery or remove the object.</li>"
                  "<li>Use <b>Export</b> for a PDF report, an Excel file, a CSV table or an image. The page <b>Runs</b> compares runs.</li>"
                  "<li>Turn the 3D hand with the mouse. The colour of a finger shows its force. <b>F11</b> is the presentation mode. The red <b>E-STOP</b> (or Esc) opens the hand on every page.</li></ol>"
                  "<h3>Real or simulated</h3><p>The EEG circuit and its recordings are real. Without a sensor on a board, the EMG signal is simulated. The motors, the exoskeleton and the prosthetic hand on the screen are simulated, "
                  "and the classifier was trained on pseudo-labels. No test on patients was done. This is not a medical device.</p>"
                  "<h3>Credits</h3><p>Case 1 uses the HERO hand exoskeleton by R. S. Araujo et al. (Frontiers in Neuroscience, 2021), CAD licence CC BY-NC-SA 4.0.</p>")})
TXT["ar"].update({"demo": "وضع العرض (سيناريو تلقائي)", "console": "سجل الأحداث", "tab_live": "مباشر", "tab_results": "النتائج", "tab_about": "عن المشروع",
    "gauge_force": "قوة القبضة", "gauge_q": "الإغلاق", "control": "إشارة التحكم", "ctl_EEG": "EEG (المخ)", "ctl_EMG": "EMG (العضلة، محاكاة)", "ctl_EMG_board": "EMG (العضلة، من البوردة)", "ctl_EEG+EMG": "EEG + EMG مع بعض", "effort": "انقباض العضلة (EMG محاكاة)", "emg_lost": "قطب الـ EMG مفصول", "quality": "جودة الإشارة", "pid_live": "ضبط الـ PID (مباشر)", "cad_view": "منظر CAD (صور جاهزة حسب الإغلاق المحاكى)",
    "exported": "اتصدّر في {p}", "demo_on": "بدأ العرض (سيناريو إشارة التحكم المختارة)", "pick_result": "شكل النتيجة",
    "about_txt": ("<h3>البرنامج بيعمل إيه</h3><p>بيشغل السلسلة كلها على الكمبيوتر: إشارة المخ بتتحول لـ 13 خاصية، وبعدها Random Forest بيحدد الحالة (مسترخي، مركز، نعسان)، أو إشارة العضلة بتتحول لأمر قفل وفتح. "
                  "بعد كده نظام الأمان بيراجع الأمر، والـ PID بيحرك كل ماتور، والنتيجة بتظهر في الرسومات والعدادات والإيد الـ 3D.</p>"
                  "<h3>طريقة الاستخدام</h3><ol><li>اختار الجهاز من الصفحة الأولى واضغط <b>ابدأ</b>، أو اضغط <b>عرض تلقائي</b> يشتغل لوحده.</li>"
                  "<li>اختار إشارة التحكم: EEG أو EMG أو الاتنين. في الـ EMG حرك مؤشر العضلة.</li>"
                  "<li>لو معاك بوردة: وصل كابل USB والبرنامج هيلاقيها ويبدأ لوحده. أول مرة بس اضغط <b>تثبيت البرنامج</b> من صفحة <b>البوردات</b>.</li>"
                  "<li>من <b>ظروف الاختبار</b> تقدر تعطل حساس، أو تضعف البطارية، أو تشيل الجسم من الإيد.</li>"
                  "<li>من <b>تصدير</b> احفظ تقرير PDF أو ملف Excel أو جدول CSV أو صورة. وصفحة <b>التجارب</b> بتقارن بين التجارب.</li>"
                  "<li>لف الإيد الـ 3D بالماوس، ولون الصباع بيوضح قوته. <b>F11</b> وضع المناقشة. وزرار <b>إيقاف طوارئ</b> الأحمر (أو Esc) بيفتح الإيد من أي صفحة.</li></ol>"
                  "<h3>حقيقي ولا محاكاة</h3><p>دايرة الـ EEG وتسجيلاتها حقيقية. من غير حساس على البوردة، إشارة الـ EMG محاكاة. المواتير والهيكل الخارجي واليد الصناعية اللي على الشاشة محاكاة، "
                  "والمصنف اتدرب على تصنيفات تقديرية. مفيش تجربة على مرضى، والبرنامج مش جهاز طبي.</p>"
                  "<h3>المصادر</h3><p>الحالة الأولى مبنية على هيكل HERO من R. S. Araujo وآخرين (Frontiers in Neuroscience, 2021)، ورخصة ملفات الـ CAD هي CC BY-NC-SA 4.0.</p>")})


TXT["en"].update({"tab_act": "Actuators", "tab_board": "Boards", "tab_runs": "Runs", "cond": "Test conditions", "fault": "Fault", "object": "Object in the hand", "flimit": "Force limit",
    "f_none": "No fault", "f_wire": "Force sensor wire broken", "f_low": "Force sensor reads 20 % low", "f_pos": "Position sensor stuck", "f_bat": "Weak battery (9.6 V)",
    "export_grp": "Export", "keys": "Keys: F5 start, F6 pause, F7 demo, Esc E-STOP, Ctrl+P PDF report", 
    "send_pc": "Send the EEG state from the PC to the board", "board_cmd": "Commands", "board_msg": "Messages of the board", "send": "Send", "runs_hint": "Every finished run is added here. Select one or more runs to compare them.",
    "save_table": "Save table (CSV)", "clear": "Clear"})
TXT["ar"].update({"tab_act": "المواتير", "tab_board": "البوردات", "tab_runs": "التجارب", "cond": "ظروف الاختبار", "fault": "العطل", "object": "فيه جسم في الإيد", "flimit": "حد القوة",
    "f_none": "بدون عطل", "f_wire": "سلك حساس القوة مقطوع", "f_low": "حساس القوة بيقرا أقل 20 %", "f_pos": "حساس الحركة واقف", "f_bat": "بطارية ضعيفة (9.6 V)",
    "export_grp": "تصدير", "keys": "الاختصارات: F5 ابدأ، F6 إيقاف مؤقت، F7 عرض، Esc طوارئ، Ctrl+P تقرير PDF", 
    "send_pc": "ابعت حالة الـ EEG من الكمبيوتر للبوردة", "board_cmd": "الأوامر", "board_msg": "رسائل اللبوردة", "send": "إرسال", "runs_hint": "كل تجربة بتخلص بتتضاف هنا. اختار تجربة أو أكتر للمقارنة.",
    "save_table": "حفظ الجدول (CSV)", "clear": "مسح"})
FAULTS = ("f_none", "f_wire", "f_low", "f_pos", "f_bat")
TXT["en"].update({"keys": "Keys: F5 start, F6 pause, F7 demo, F11 presentation, Esc E-STOP, Ctrl+P PDF report", "estop_btn": "E-STOP", "estop_on": "STOPPED: press to release", "estop_tip": "Stops and opens the hand on every page (key: Esc)",
    "present": "Presentation", "present_tip": "Full screen with large text (key: F11)", "exit_present": "Exit (F11)", "next_dev": "Other device", 
    "start_btn": "Start", "demo_btn": "Demo", "gauge_p": "Pressure", "of_limit": "of the limit", "touched": "object touched", "closed_empty": "closed, no object",
    "slider_hint": "EMG mode: move the muscle slider on the left.", "src1_emg": "Muscle slider (no EEG)", "emg_ok": "EMG electrode: connected", "emg_bad": "EMG electrode: off", "mental": "mental state", "limit_txt": "force limit = 100 % pressure", "turn": "Drag: turn    Wheel: zoom    Double click: first view",
    "v_main": "Start", "v_back": "Back", "v_palm": "Palm", "v_side": "Side", "touch": "touch", "limit": "limit", "f_index": "Index", "f_middle": "Middle", "f_ring": "Ring", "f_little": "Little", "f_thumb": "Thumb", "eeg_v": "EEG [V]", "emg_c": "EMG command",
    "force_ax": "grip force [N]", "clo_ax": "closure [%]", "reference": "reference", "closure_l": "closure", })
TXT["ar"].update({"keys": "الاختصارات: F5 ابدأ، F6 إيقاف مؤقت، F7 عرض، F11 وضع المناقشة، Esc طوارئ، Ctrl+P تقرير PDF", "estop_btn": "إيقاف طوارئ", "estop_on": "متوقف: اضغط للإلغاء", "estop_tip": "بيوقف الإيد ويفتحها من أي صفحة (زرار Esc)",
    "present": "وضع المناقشة", "present_tip": "شاشة كاملة بخط كبير (زرار F11)", "exit_present": "خروج (F11)", "next_dev": "الجهاز التاني", 
    "start_btn": "ابدأ", "demo_btn": "عرض تلقائي", "gauge_p": "الضغط", "of_limit": "من الحد", "touched": "لمست الجسم", "closed_empty": "مقفولة من غير جسم",
    "slider_hint": "وضع الـ EMG: حرك مؤشر العضلة.", "src1_emg": "مؤشر العضلة (بدون EEG)", "emg_ok": "قطب الـ EMG: متوصل", "emg_bad": "قطب الـ EMG: مفصول", "turn": "اسحب: لف    العجلة: تقريب    ضغطتين: المنظر الأول",
    "v_main": "البداية", "v_back": "الضهر", "v_palm": "الكف", "v_side": "الجنب", "touch": "لمس", "limit": "الحد", "f_index": "السبابة", "f_middle": "الوسطى", "f_ring": "البنصر", "f_little": "الخنصر", "f_thumb": "الإبهام",
    "row:pressure [% of limit]": "الضغط [% من الحد]", })
TXT["en"].update({
    "export_pdf": "PDF report", "export_xlsx": "Excel", "export_csv": "CSV", "export_png": "Image", "export_all": "Export all (PDF, Excel, CSV, image)", "open_folder": "Open the folder",
    "no_run": "Nothing to export yet. Start a run first.", "last": "Last session", "no_last": "No session on this computer yet", "l_time": "Date", "l_control": "Signal", "l_source": "Source",
    "l_duration": "Duration", "l_grasps": "Grasps", "l_force": "Peak force", "l_checks": "Checks passed", "start_sub": "choose the signal yourself", "demo_sub": "runs by itself, 30 s",
    "welcome_hint": "Choose a device and press Start, or press Demo. You can also just connect a board: the program starts by itself",
    "b_type": "Type of the board", "b_port": "Port", "b_auto": "Find by itself", "b_none": "No board on the USB cable", "b_search": "Plug the USB cable of the board. The program finds it and starts by itself.",
    "b_ask": "Board found on {p}. Asking which program it has ...", "b_test": "test signal, no sensor connected", "b_sensor": "sensor connected",
    "b_noprog": "The board on {p} does not have the program of this project. Press \"Install the program\".", "b_gone": "The board was disconnected. The hand opens.", "b_err": "The port {p} cannot be opened: {e}",
    "b_wait": "Connect a board first. The run then starts by itself.", "b_live": "Live from the board",
    "b_wrong": "The board sends only {s}. Install the {w} program, or choose {s} as control signal.", "b_emg": "EMG from the board: {v} mV", "b_noact": "This board only sends the signal. The hand on the screen is a simulation.",
    "d_title": "Install the program on the board", "d_go": "Install", "d_find": "Find the type", "d_close": "Close", "d_case": "Device", "d_signal": "Signal",
    "d_hint": "The program that is on the board now is replaced.", "d_find_run": "Looking for the type of the board ...", "d_find_ok": "Found: {b}", "d_find_no": "The type was not found. Choose it from the list.",
    "d_run": "Installing. Do not remove the cable ...", "d_ok": "Done. The program on the board was checked.", "d_fail": "Not installed: {e}",
    "d_other": "This board gets its program from the Arduino IDE: save the Arduino code, open it in the Arduino IDE, choose your board and press Upload. This program then finds the board by itself.",
    "b_sup": "Supported boards", "s_both": "signal and motors", "s_sig": "signal", "s_here": "from this program", "s_ide": "Arduino IDE", "s_how": "How it gets the program",
    "d_saved": "Saved in {p}", "prev": "Previous", "next": "Next", "row_board": "board"})
TXT["ar"].update({
    "export_pdf": "تقرير PDF", "export_xlsx": "Excel", "export_csv": "CSV", "export_png": "صورة", "export_all": "تصدير الكل (PDF و Excel و CSV وصورة)", "open_folder": "افتح الفولدر",
    "no_run": "مفيش حاجة تتصدر لسه. ابدأ تجربة الأول.", "last": "آخر جلسة", "no_last": "مفيش جلسات على الجهاز ده لسه", "l_time": "التاريخ", "l_control": "الإشارة", "l_source": "المصدر",
    "l_duration": "المدة", "l_grasps": "المسكات", "l_force": "أقصى قوة", "l_checks": "الاختبارات", "start_sub": "انت بتختار الإشارة", "demo_sub": "بيشتغل لوحده 30 ثانية",
    "welcome_hint": "اختار جهاز واضغط ابدأ، أو اضغط عرض تلقائي. وممكن توصل البوردة بس والبرنامج هيبدأ لوحده",
    "b_type": "نوع البوردة", "b_port": "المنفذ", "b_auto": "يعرفها لوحده", "b_none": "مفيش بوردة على كابل USB", "b_search": "وصل كابل USB بتاع البوردة، والبرنامج هيلاقيها ويبدأ لوحده.",
    "b_ask": "فيه بوردة على {p}. بنسألها عليها برنامج إيه ...", "b_test": "إشارة اختبار، مفيش حساس متوصل", "b_sensor": "الحساس متوصل",
    "b_noprog": "البوردة اللي على {p} مش عليها برنامج المشروع. اضغط \"تثبيت البرنامج\".", "b_gone": "البوردة اتفصلت. الإيد بتفتح.", "b_err": "المنفذ {p} مش بيفتح: {e}",
    "b_wait": "وصل البوردة الأول، والتجربة هتبدأ لوحدها.", "b_live": "مباشر من البوردة",
    "b_wrong": "البوردة بتبعت {s} بس. ثبت برنامج الـ {w}، أو اختار {s} كإشارة تحكم.", "b_emg": "الـ EMG من البوردة: {v} مللي فولت", "b_noact": "البوردة دي بتبعت الإشارة بس، والإيد اللي على الشاشة محاكاة.",
    "d_title": "تثبيت البرنامج على البوردة", "d_go": "تثبيت", "d_find": "اعرف النوع", "d_close": "قفل", "d_case": "الجهاز", "d_signal": "الإشارة",
    "d_hint": "البرنامج اللي على البوردة دلوقتي هيتبدل.", "d_find_run": "بندور على نوع البوردة ...", "d_find_ok": "النوع: {b}", "d_find_no": "النوع ما اتعرفش. اختاره من القايمة.",
    "d_run": "جاري التثبيت. ما تشيلش الكابل ...", "d_ok": "تم. البرنامج اللي على البوردة اتراجع.", "d_fail": "ما اتثبتش: {e}",
    "d_other": "البوردة دي بتاخد برنامجها من Arduino IDE: احفظ كود الأردوينو، افتحه في Arduino IDE، اختار بوردتك واضغط Upload. بعدها البرنامج ده هيلاقي البوردة لوحده.",
    "b_sup": "البوردات اللي بتشتغل", "s_both": "الإشارة والمواتير", "s_sig": "الإشارة", "s_here": "من البرنامج ده", "s_ide": "Arduino IDE", "s_how": "البرنامج بينزل عليها",
    "d_saved": "اتحفظ في {p}", "prev": "السابق", "next": "التالي", "row_board": "البوردة",
    "row:window quality": "جودة الإشارة", "row:pressure [% of limit]": "الضغط [% من الحد]"})
TXT["en"].update({
    "stop": "Stop", "stop_tip": "Ends this run and opens the hand (key: F8). The plots stay, and the run can be exported.\nE-STOP is only for an emergency.",
    "stopped": "Stopped. The hand opens. The run can be exported, Start begins a new one.", "demo": "Demo (runs by itself)", "export_all": "Export everything", "browse": "Browse CSV ...",
    "device": "Device", "keys": "F5 start   F6 pause   F8 stop   F7 demo   F11 presentation   Esc E-STOP   Ctrl+P PDF",
    "ex_title": "Export finished", "ex_done": "Saved in this folder:", "ex_open": "Open the file", "ex_moved": "Windows does not let the program write in its own folder, so this folder is used.",
    "ex_fail": "The file could not be written:\n{p}\n\n{e}\n\nIs the file open in another program? Close it and export again.",
    "b_type": "Board", "b_auto": "find by itself", "b_install": "Install the program", "b_save": "Save the Arduino code",
    "g_setup": "Set up the board, step by step", "g_needs": "Wiring", "go_live": "Show the run", "use_sensor": "Read my sensor", "use_test": "Test signal",
    "s1": "Choose your board", "s2": "Choose the device and the signal", "s3": "Plug in the USB cable", "s4": "Install the program on the board (first time only)", "s5": "The run starts by itself",
    "s3_no": "Waiting for the cable ...", "s3_ok": "Board found on {p}", "s3_many": "More than one port. Choose yours:", "s4_ok": "The board has the right program", "s4_no": "This board has no program of the project yet. Press the button.",
    "s4_wait": "Asking the board ...", "s4_other": "The board has the program for {c}, {s}. Press the button to change it.", "s4_hint": "From then on, plugging in the cable is enough.",
    "s5_no": "Starts as soon as the steps above are green.", "s5_ok": "The board is read and the run is on.", "s5_stop": "The board is read. Press Start to begin.",
    "ok_line": "OK: {b} is connected and read", "no_board_start": "No board is read yet. Follow the steps on this page.",
    "row_board": "board"})
TXT["ar"].update({
    "stop": "وقف", "stop_tip": "بينهي التجربة دي ويفتح الإيد (زرار F8). الرسومات بتفضل، وتقدر تصدر التجربة.\nزرار الطوارئ للطوارئ بس.",
    "stopped": "وقفت. الإيد بتفتح. تقدر تصدر التجربة، وابدأ بتعمل تجربة جديدة.", "demo": "عرض (بيشتغل لوحده)", "export_all": "تصدير الكل", "reset": "من الأول", "resume": "كمل",
    "device": "الجهاز", "keys": "F5 ابدأ   F6 إيقاف مؤقت   F8 وقف   F7 عرض   F11 وضع المناقشة   Esc طوارئ   Ctrl+P PDF",
    "ex_title": "التصدير خلص", "ex_done": "اتحفظ في الفولدر ده:", "ex_open": "افتح الملف", "ex_moved": "ويندوز مش بيسمح للبرنامج يكتب في الفولدر بتاعه، فاستخدمنا الفولدر ده.",
    "ex_fail": "الملف ما اتكتبش:\n{p}\n\n{e}\n\nالملف مفتوح في برنامج تاني؟ اقفله وصدر تاني.",
    "b_type": "البوردة", "b_auto": "يعرفها لوحده", "b_install": "تثبيت البرنامج", "b_save": "احفظ كود الأردوينو",
    "g_setup": "تجهيز البوردة خطوة بخطوة", "g_needs": "التوصيل", "go_live": "اعرض التجربة", "use_sensor": "اقرا الحساس بتاعي", "use_test": "إشارة اختبار",
    "s1": "اختار البوردة", "s2": "اختار الجهاز والإشارة", "s3": "وصل كابل USB", "s4": "تثبيت البرنامج على البوردة (أول مرة بس)", "s5": "التجربة بتبدأ لوحدها",
    "s3_no": "مستنيين الكابل ...", "s3_ok": "لقينا بوردة على {p}", "s3_many": "فيه أكتر من منفذ. اختار بتاعك:", "s4_ok": "البوردة عليها البرنامج الصح", "s4_no": "البوردة لسه مش عليها برنامج المشروع. اضغط الزرار.",
    "s4_wait": "بنسأل البوردة ...", "s4_other": "البوردة عليها برنامج {c}، {s}. اضغط الزرار عشان تغيره.", "s4_hint": "بعد كده يكفي توصل الكابل بس.",
    "s5_no": "هتبدأ أول ما الخطوات اللي فوق تبقى خضرا.", "s5_ok": "البوردة اتقرت والتجربة شغالة.", "s5_stop": "البوردة اتقرت. اضغط ابدأ.",
    "ok_line": "تمام: {b} متوصلة وبتتقري", "no_board_start": "لسه مفيش بوردة بتتقري. امشي على الخطوات اللي هنا."})
TXT["en"].update({
    "s4": "The program installs its code on the board", "s4_no": "No code of this project on the board yet.", "s4_auto": "Installing the code ...  {p} %", "s4_hint": "Nothing to type. From then on, plugging in the cable is enough.",
    "b_install": "Install now", "auto_inst": "Install the code by itself when a board is plugged in", "auto_start": "Installing the code on the {b}. Do not remove the cable.", "auto_fail": "Not installed: {e}",
    "pill_on": "Connected: {b}", "pill_off": "Disconnected", "pill_inst": "Installing {p} %", "pill_wait": "Reading the board ...",
    "tab_set": "Hand settings", "h_speed": "Hand speed", "h_force": "Grip force (load)", "h_on": "EMG: close above", "h_hold": "Confirmation time", "h_focus": "EEG: certainty needed",
    "h_ai": "AI: set it for me", "h_default": "Default", "h_note": "Force: 100 % is the design limit of the hand. It can only be lowered.",
    "t_rest": "Relax the muscle ...  {s}", "t_hold": "Contract and hold ...  {s}", "t_ok": "Done. AI: close above {on} %, open below {off} %, confirmation {hold} ms.",
    "t_fail": "No clear difference between rest and contraction. Check the sensor and try again.", "t_none": "Choose the EMG signal (or both) first.",
    "as_btn": "Ask Nabd", "as_title": "Nabd", "as_sub": "Your assistant in this program. Works without internet.", "as_type": "Write here, Arabic or English ...", "as_send": "Send",
    "as_board_wait": "{b}. Now plug its USB cable into the computer. I install the code and connect by myself; watch the sign at the top turn green.", "as_board_ok": "{b} is connected. Press Start.",
    "as_no_motor": "This board only sends the signals; the hand moves on the screen.", "as_connected": "Connected: {b}. The run is on.", "as_busy": "Stop the run first, then I can do it.",
    "as_case_first": "Which case first?", "as_nothing": "There is no run to export yet. Press Start first."})
TXT["ar"].update({
    "s4": "البرنامج بينزل الكود على البوردة لوحده", "s4_no": "البوردة لسه مش عليها كود المشروع.", "s4_auto": "بينزل الكود ...  {p} %", "s4_hint": "مش هتكتب حاجة. بعد كده يكفي توصل الكابل.",
    "b_install": "ثبت دلوقتي", "auto_inst": "نزل الكود لوحده أول ما أوصل بوردة", "auto_start": "بنزل الكود على {b}. ما تشيلش الكابل.", "auto_fail": "ما اتثبتش: {e}",
    "pill_on": "متوصل: {b}", "pill_off": "مش متوصل", "pill_inst": "بيتثبت {p} %", "pill_wait": "بيقرا البوردة ...",
    "tab_set": "إعدادات الإيد", "h_speed": "سرعة الإيد", "h_force": "قوة القبضة (اللود)", "h_on": "EMG: اقفل فوق", "h_hold": "زمن التأكيد", "h_focus": "EEG: نسبة التأكد المطلوبة",
    "h_ai": "الـ AI يظبطها ليا", "h_default": "الأصلية", "h_note": "القوة: الـ 100 % هي حد تصميم الإيد، تقدر تقللها بس.",
    "t_rest": "ارخي العضلة ...  {s}", "t_hold": "شد العضلة وثبت ...  {s}", "t_ok": "تم. الـ AI: اقفل فوق {on} %، افتح تحت {off} %، تأكيد {hold} مللي ثانية.",
    "t_fail": "مفيش فرق واضح بين الراحة والشد. راجع الحساس وجرب تاني.", "t_none": "اختار إشارة EMG (أو الاتنين) الأول.",
    "as_btn": "اسأل نبض", "as_title": "نبض", "as_sub": "مساعدك جوه البرنامج، وشغال من غير إنترنت.", "as_type": "اكتب هنا، عربي أو إنجليزي ...", "as_send": "إرسال",
    "as_board_wait": "{b}. وصل دلوقتي كابل الـ USB في الكمبيوتر. أنا هنزل الكود وأوصل لوحدي، وهتلاقي العلامة اللي فوق بقت خضرا.", "as_board_ok": "{b} متوصلة. اضغط ابدأ.",
    "as_no_motor": "البوردة دي بتبعت الإشارة بس، والإيد بتتحرك على الشاشة.", "as_connected": "متوصل: {b}. التجربة شغالة.", "as_busy": "وقف التجربة الأول وبعدين أعملها.",
    "as_case_first": "أنهي Case الأول؟", "as_nothing": "لسه مفيش تجربة تتصدر. اضغط ابدأ الأول."})
# what to connect to each board: (EEG, EMG, driver of the USB chip)
WIRING = {
    "esp32": ("ADS1115: VDD to 3V3, GND to GND, SDA to GPIO 21, SCL to GPIO 22. EEG amplifier output to A1 of the ADS1115", "MyoWare 2.0: + to 3V3, - to GND, ENV to GPIO 35", "CP2102, CH340"),
    "uno": ("ADS1115: VDD to 5V, GND to GND, SDA to A4, SCL to A5. EEG amplifier output to A1 of the ADS1115", "MyoWare 2.0: + to 5V, - to GND, ENV to A1", "CH340"),
    "mega": ("ADS1115: VDD to 5V, GND to GND, SDA to 20, SCL to 21. EEG amplifier output to A1 of the ADS1115", "MyoWare 2.0: + to 5V, - to GND, ENV to A1", "CH340"),
    "other": ("EEG amplifier output to A1, GND to GND", "MyoWare 2.0: + to the supply pin of the board, - to GND, ENV to A0", "CH340, CP2102"),
}
WIRING["nano"] = WIRING["uno"]
for _k, _eeg, _emg, _drv in (("esp32s3", "GPIO 2", "GPIO 1", "CH343, CP2102"), ("esp32s2", "GPIO 2", "GPIO 1", "CH340, CP2102"), ("esp32c3", "GPIO 1", "GPIO 0", "CH340"),
                             ("leonardo", "A1", "A0", "Arduino"), ("pico", "A1 (GP27)", "A0 (GP26)", "-"), ("pico2", "A1 (GP27)", "A0 (GP26)", "-")):
    WIRING[_k] = (f"EEG amplifier output to {_eeg}, GND to GND", f"MyoWare 2.0: + to 3V3 (5V on a Leonardo), - to GND, ENV to {_emg}", _drv)
WIRING["esp8266"] = ("EEG amplifier output to A0 (one sensor at a time), GND to GND", "MyoWare 2.0: + to 3V3, - to GND, ENV to A0", "CH340, CP2102")


def ltr(text: str) -> str:
    """English text inside an Arabic sentence: keeps its own order."""
    return f"\u2066{text}\u2069" if SET["lang"] == "ar" else text


def needs_text(kind: str, case: int, signal: str) -> str:
    """Page Boards: what the chosen board needs, for the chosen device and signal."""
    ar, k = SET["lang"] == "ar", kind if kind in WIRING else "esp32"
    eeg, emg, driver = WIRING[k]
    wire = ltr(emg if signal == "EMG" else eeg)
    motors = k in ("esp32", "mega") or (k in ("uno", "nano") and case == 1)
    own = kind != "other"                                        # the program installs the code itself
    code = ltr(f"<i>{sketch_of(k, case, signal).name}.ino</i>")
    name = L(BOARDS[k])
    if ar:
        rows = [("الكابل", f"كابل USB بينقل داتا، مش كابل شحن بس. لو ويندوز مش شايف البوردة نزل تعريف {ltr(driver)}."),
                ("الكود", f"{code}<br>" + ("البرنامج بينزله بنفسه أول ما توصل البوردة، من غير Arduino IDE ومن غير ما تكتب كود." if own else "دوس <b>احفظ كود الأردوينو</b>، افتحه في Arduino IDE، اختار بوردتك واضغط Upload.")),
                ("من غير حساس", "مش محتاج حاجة تاني. البوردة بتبعت إشارة اختبار والتجربة بتشتغل، والمواتير واقفة."),
                (f"حساس {signal}", wire + "<br>" + ("بعدها اضغط <b>اقرا الحساس بتاعي</b>." if k == "other" else "البوردة بتحس بيه لوحدها.")),
                ("المواتير", f"اختياري: الرسم في {ltr('01_Hardware')}. لازم معايرة قبل ما تتحرك." if motors else "البوردة دي بتبعت الإشارة بس مع الجهاز ده. الإيد بتتحرك على الشاشة.")]
        if signal == "EEG":
            rows.insert(4, ("الأقطاب", "قطبين على الجبهة وقطب مرجع ورا الودن، على دايرة الـ EEG (AD620 و TL072). الدايرة على بطارية، واللابتوب مش على الشاحن."))
    else:
        rows = [("Cable", f"A USB cable with data lines, not a charging cable. If Windows does not see the board, install the driver ({driver})."),
                ("Code", f"{code}. " + ("The program writes it to the board by itself when you plug it in. No Arduino IDE and no typing." if own else "Press <b>Save the Arduino code</b>, open it in the Arduino IDE, choose your board and press Upload.")),
                ("Without a sensor", "Nothing else. The board sends a test signal and the run works. The motors stay off."),
                (f"{signal} sensor", wire + (". Then press <b>Read my sensor</b>." if k == "other" else ". The board notices it by itself.")),
                ("Motors", "Optional, wiring in <i>01_Hardware</i>. They need a calibration before they move." if motors else "With this device the board only sends the signal. The hand moves on the screen.")]
        if signal == "EEG":
            rows.insert(4, ("Electrodes", "Two on the forehead and a reference behind the ear, on the EEG circuit (AD620, TL072). Run the circuit from a battery and the laptop without its charger."))
    head = f"<b>{name}</b> &nbsp;|&nbsp; {CASE_NAMES[case][SET['lang']].split(' (')[0]} &nbsp;|&nbsp; {signal}"
    return f"<p>{head}</p><table cellspacing='0' cellpadding='3'>" + "".join(f"<tr><td><b>{a}</b>&nbsp;&nbsp;</td><td>{chr(0x200F) * ar}{b}</td></tr>" for a, b in rows) + "</table>"


ACT_COLORS = ("#0d9488", "#7c3aed", "#d97706", "#2563eb", "#be123c")


def T(key: str, **kw) -> str:
    s = TXT[SET["lang"]].get(key) or TXT["en"].get(key) or key
    return s.format(**kw) if kw else s


def L(text: str) -> str:
    """Arabic text on the screen for an English label (software/eegbio/arabic.py)."""
    return arabic.AR.get(text, text) if SET["lang"] == "ar" else text


def project_title() -> str:
    return WELCOME_LINES_AR[0] if SET["lang"] == "ar" else PROJECT_TITLE


THEMES = {
    "light": dict(bg="#f1f5f9", panel="#ffffff", fg="#0f172a", plot_bg="#ffffff", grid="#cbd5e1", eeg="#111827", view_bg="#f8fafc", muted="#64748b", accent="#0d9488", c1="#0d9488", c2="#7c3aed"),
    "dark": dict(bg="#0b1220", panel="#162032", fg="#e6edf6", plot_bg="#162032", grid="#33445c", eeg="#dbe7f5", view_bg="#0b1220", muted="#9fb0c6", accent="#2dd4bf", c1="#2dd4bf", c2="#a78bfa"),
}


def TH() -> dict:
    return THEMES[SET["theme"]]


def apply_theme(app) -> None:
    th = TH()
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(th["bg"]))
    pal.setColor(QPalette.WindowText, QColor(th["fg"]))
    pal.setColor(QPalette.Base, QColor(th["panel"]))
    pal.setColor(QPalette.AlternateBase, QColor(th["bg"]))
    pal.setColor(QPalette.Text, QColor(th["fg"]))
    pal.setColor(QPalette.Button, QColor(th["panel"]))
    pal.setColor(QPalette.ButtonText, QColor(th["fg"]))
    pal.setColor(QPalette.Highlight, QColor("#0d9488"))
    pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    pal.setColor(QPalette.ToolTipBase, QColor(th["panel"]))
    pal.setColor(QPalette.ToolTipText, QColor(th["fg"]))
    pal.setColor(QPalette.Link, QColor(th["accent"]))
    pal.setColor(QPalette.BrightText, QColor("#ffffff"))
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(th["muted"]))
    app.setPalette(pal)
    app.setStyle("Fusion")
    app.setStyleSheet(
        f"QPushButton{{background:{th['panel']}; color:{th['fg']}; border:1px solid {th['grid']}; border-radius:7px; padding:5px 10px;}}"
        f"QPushButton:hover{{border-color:#0d9488;}} QPushButton:disabled{{color:{th['muted']};}}"
        f"QGroupBox{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:9px; margin-top:18px; padding-top:8px; font-weight:600;}}"
        "QGroupBox::title{subcontrol-origin:margin; left:8px;}"
        f"QTabWidget::pane{{border:none;}} QTabBar::tab{{background:transparent; color:{th['muted']}; padding:8px 14px; min-width:88px; font-weight:600; border-bottom:3px solid transparent;}}"
        f"QTabBar::tab:selected{{color:{th['accent']}; border-bottom:3px solid {th['accent']};}} QTabBar::tab:hover{{color:{th['fg']};}}"
        f"QHeaderView::section{{background:{th['bg']}; color:{th['fg']}; border:none; border-bottom:1px solid {th['grid']}; padding:5px; font-weight:600;}}"
        f"QTableWidget{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:7px; gridline-color:{th['bg']};}}"
        f"QPlainTextEdit,QLineEdit{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:7px; padding:3px 6px;}}"
        f"QProgressBar{{background:{th['bg']}; border:1px solid {th['grid']}; border-radius:7px; text-align:center; min-height:20px; font-weight:600;}} QProgressBar::chunk{{background:#5eead4; border-radius:6px;}}"
        f"QSlider::groove:horizontal{{height:5px; background:{th['grid']}; border-radius:2px;}} QSlider::handle:horizontal{{width:16px; margin:-6px 0; border-radius:8px; background:#0d9488;}}"
        f"QComboBox{{background:{th['panel']}; color:{th['fg']}; selection-background-color:#0d9488; selection-color:#ffffff;}}"
        f"QComboBox QAbstractItemView{{background:{th['panel']}; color:{th['fg']}; border:1px solid #0d9488;"
        f" selection-background-color:#0d9488; selection-color:#ffffff; outline:0; padding:2px;}}"
        f"QComboBox QAbstractItemView::item{{min-height:26px; padding:2px 8px; color:{th['fg']};}}"
        f"QComboBox QAbstractItemView::item:selected{{background:#0d9488; color:#ffffff;}}"
        f"QComboBox QAbstractItemView::item:hover{{background:#14b8a6; color:#ffffff;}}")
    app.setStyleSheet(app.styleSheet() + (
        f"QCheckBox{{color:{th['fg']}; spacing:7px;}} QCheckBox::indicator{{width:16px; height:16px; border:2px solid {th['muted']}; border-radius:4px; background:{th['panel']};}}"
        f"QCheckBox::indicator:checked{{background:{th['accent']}; border-color:{th['accent']}; image:url(\"{(HERE / 'icons' / 'check.png').as_posix()}\");}}"
        f"QScrollBar:vertical{{background:transparent; width:11px;}} QScrollBar::handle:vertical{{background:{th['grid']}; border-radius:5px; min-height:32px;}}"
        f"QScrollBar:horizontal{{background:transparent; height:11px;}} QScrollBar::handle:horizontal{{background:{th['grid']}; border-radius:5px; min-width:32px;}}"
        "QScrollBar::add-line,QScrollBar::sub-line{width:0; height:0;} QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}"
        f"QToolTip{{background:{th['panel']}; color:{th['fg']}; border:1px solid {th['accent']}; padding:4px;}} QStatusBar{{color:{th['fg']};}} QStatusBar::item{{border:none;}}"
        f"QTableWidget::item:selected{{background:{th['accent']}; color:{'#ffffff' if SET['theme'] == 'light' else '#0b1220'};}} QTableCornerButton::section{{background:{th['bg']}; border:none;}}"
        f"QDialog{{background:{th['bg']};}}"))
    app.setLayoutDirection(Qt.RightToLeft if SET["lang"] == "ar" else Qt.LeftToRight)
    f = app.font()
    f.setPointSize(SET["font"])
    app.setFont(f)
# ============================================================================== EDIT HERE: names of the two cases (shown on the welcome page and on the GUI)
CASE_NAMES = {1: {"en": "Hand Exoskeleton (weak hand, EEG + EMG)", "ar": "هيكل خارجي لليد (يد ضعيفة، EEG + EMG)"},
              2: {"en": "Prosthetic Hand (forearm amputation, EEG + EMG)", "ar": "يد صناعية (بتر الساعد، EEG + EMG)"}}
CASES: dict = {
    1: dict(params=exoskeleton, frames="cad_frames/Case1_Hand_Exoskeleton", fax=4.0, color="#0d9488", rod_max=81.9, model="case1.npz", fingers=(0, 1, 1, 0, 2),
            views={"v_back": ((0, -.25, 1), (0, 1, 0)), "v_palm": ((-.25, .15, -1), (0, 1, 0)), "v_side": ((-1, .15, .1), (0, 0, 1))},
            card_en="HERO glove for a weak hand. 3 actuators push and pull the cables on the back of the fingers.",
            card_ar="جوانتي HERO لليد الضعيفة. 3 مواتير بتزق وتشد كابلات على ضهر الصوابع."),
    2: dict(params=prosthetic_hand, frames="cad_frames/Case2_Prosthetic_Hand", fax=9.0, color="#7c3aed", rod_max=45.0, model="case2.npz", fingers=(0, 1, 2, 3, 4),
            views={"v_back": ((0, -.25, 1), (0, 1, 0)), "v_palm": ((.15, .15, -1), (0, 1, 0)), "v_side": ((1, .1, .1), (0, 0, 1))},
            card_en="Full hand for a forearm amputation. 5 linear actuators, one for each finger, and a thumb servo.",
            card_ar="يد كاملة لبتر الساعد. 5 مواتير خطية، واحد لكل صباع، وسيرفو للإبهام."),
}
CLOSURE_MAX = 118.0          # top of the closure plot; 100 % = object touched, what comes after is shown as pressure (force / force limit)

TICK_MS = 40                 # GUI tick; the control loop runs at 1 kHz inside it
PLOT_EVERY = 5               # redraw plots every N ticks
HIST_S = 30.0                # default seconds of history in the q/force plots (changed by SET["hist"])
EEG_SHOW_S = 10.0

# =============================================================================== simulation engine (no Qt)
class Engine:
    """EEG samples, manual decisions or simulated EMG -> supervisor -> PID -> actuators -> hand and object."""

    def __init__(self, case: int = 1, control: str = "EEG") -> None:
        self.case = case if case in CASES else 1
        self.cp = CASES[self.case]
        self.params = self.cp["params"]()
        self.control = control
        self.model = load_model(MODEL_PATH)
        self.sim: HandSimulator | None = None
        self.reset(37.0)

    def reset(self, fs: float) -> None:
        old = self.sim
        self.fs = fs
        self.est = StateEstimator(fs, self.model)
        self.sim = HandSimulator(self.params, self.control)
        if old is not None:                      # keep what the user set on the screen
            self.sim.sup.estop, self.sim.effort = old.sup.estop, old.effort
            self.sim.force_gain, self.sim.supply, self.sim.position_stuck = old.force_gain, old.supply, old.position_stuck
            self.sim.plant.object_present = old.plant.object_present
            self.sim.ctrl.pid.kp, self.sim.ctrl.pid.ki, self.sim.ctrl.pid.kd = old.ctrl.pid.kp, old.ctrl.pid.ki, old.ctrl.pid.kd
        self.apply_hand()
        self.pending: list[Decision] = []
        self.last: Decision | None = None
        self.drive = True
        self.last_feats: dict[str, float] | None = None
        self._left = 0.0

    def apply_hand(self) -> None:
        """Speed, force limit, EMG thresholds and EEG certainty of the person."""
        p, base = self.params, self.cp["params"]()
        k = HAND["speed"] / 100.0
        p.v_ref, p.v_touch = base.v_ref * k, base.v_touch * min(k, 1.0)
        p.N_limit = base.N_limit * HAND["force"] / 100.0
        emg = self.sim.emg
        emg.ON, emg.OFF, emg.HOLD_S = HAND["on"] / 100.0, min(HAND["off"], 0.85 * HAND["on"]) / 100.0, HAND["hold"] / 1000.0
        self.est.min_conf = HAND["focus"] / 100.0

    # ---- values shown on the screen
    @property
    def t(self) -> float:
        return self.sim.t

    @property
    def mode(self) -> str:
        return self.sim.sup.mode

    @property
    def closure(self) -> float:
        return self.sim.plant.closure

    @property
    def closing(self) -> float:
        """Closure on the screen: 0 % = open, 100 % = object touched (or fully closed without an object)."""
        return min(100.0, max(0.0, self.closure))

    @property
    def pressure(self) -> float:
        """Pressure on the object after the touch: highest fingertip force in % of the force limit."""
        return 100.0 * float(self.sim.plant.tip_force.max()) / self.params.N_limit

    def fingers(self) -> tuple:
        """Relative travel for the 3D model and fingertip force [N] of index, middle, ring, little and thumb."""
        pl, p, i = self.sim.plant, self.params, list(self.cp["fingers"])
        x, touch = (pl.s / p.stroke, p.s_contact / p.stroke) if self.case == 1 else ((pl.s - p.s_open) / (p.s_contact - p.s_open), np.ones(len(p.stroke)))
        if pl.object_present:
            x = np.minimum(x, 1.03 * touch)                      # the rest of the travel compresses the soft pads
        return x[i], pl.tip_force[i]

    @property
    def reference(self) -> float:
        return float(self.params.closure(self.sim.ctrl.ref)[list(self.params.main)].mean())

    @property
    def grip(self) -> float:
        return self.sim.plant.grip

    @property
    def rod_force(self) -> float:
        return float(self.sim.plant.rod_force.max())

    @property
    def emg_u(self) -> float:
        return self.sim.sup.emg.u

    def set_fault(self, key: str) -> None:
        self.sim.force_gain = {"f_wire": float("nan"), "f_low": 0.8}.get(key, 1.0)
        self.sim.supply = 0.8 if key == "f_bat" else 1.0
        self.sim.position_stuck = key == "f_pos"

    def set_control(self, control: str) -> None:
        self.control = self.sim.sup.source = control

    def feed(self, samples) -> None:
        for d in self.est.push(samples):
            self.pending.append(d)
            self.last = d
            w = np.fromiter(self.est.buf, float)
            if d.quality == "ok":
                self.last_feats = window_features(w, self.fs)

    def manual(self, state: int | None, lost: bool = False) -> None:
        d = Decision(self.t, state, state, 0.99, "rail" if lost else "ok", signal_lost=lost)
        self.pending.append(d)
        self.last = d

    def advance(self, sim_seconds: float, log) -> None:
        self._left += sim_seconds
        while self._left >= DT:
            self._left -= DT
            new = self.pending.pop(0) if self.pending else None
            if not self.drive:                   # watch the decisions without moving the device
                new = None
                self.sim.effort = 0.0
            self.sim.step(new)
            if self.sim.k % 2 == 0:
                log(self)


# =============================================================================== boards
class PortWatch(threading.Thread):
    """Looks for connected boards once per second. In its own thread, because the list of ports is slow on some computers."""

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.found: list = []
        self.stop_ev = threading.Event()

    def run(self) -> None:
        while not self.stop_ev.is_set():
            try:
                self.found = find_boards()
            except Exception:  # noqa: BLE001  a driver problem must not stop the program
                self.found = []
            self.stop_ev.wait(1.0)


class Job(threading.Thread):
    """Runs one slow function; the window asks for `share` (0 to 1), `result` and `error`."""

    def __init__(self, fn) -> None:
        super().__init__(daemon=True)
        self.fn, self.share, self.result, self.error, self.done = fn, 0.0, None, "", False

    def run(self) -> None:
        try:
            self.result = self.fn(lambda x: setattr(self, "share", float(x)))
        except Exception as exc:  # noqa: BLE001
            self.error = str(exc) or type(exc).__name__
        self.done = True


def sketch_of(board: str, case: int, signal: str) -> Path:
    """Folder with the source of the program of a board, for the Arduino IDE."""
    if program_of(board, case, signal) == "Any":
        return CODES / "Other_Boards" / "Any_Board_Signals"
    return CODES / ("Case1_Hand_Exoskeleton" if case == 1 else "Case2_Prosthetic_Hand") / signal / f"Case{case}_{signal}_{'ESP32' if board == 'esp32' else 'Arduino'}"


class BoardDialog(QDialog):
    """Choose the board, the device and the signal, and write the program to the board."""

    def __init__(self, win) -> None:
        super().__init__(win)
        self.win, self.job = win, None
        self.setWindowTitle(T("d_title"))
        self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        f = QFormLayout()
        v.addLayout(f)
        self.port, self.board, self.case, self.signal = QComboBox(), QComboBox(), QComboBox(), QComboBox()
        for dev, text, _ in win.watch.found:
            self.port.addItem(text if dev in text else f"{dev}   {text}", dev)
        for key, name in BOARDS.items():
            self.board.addItem(L(name), key)
        for c in sorted(CASES):
            self.case.addItem(icon(CASE_ICON[c]), CASE_NAMES[c][SET["lang"]].split(" (")[0], c)
        for q in ("EEG", "EMG", "EEG+EMG"):
            self.signal.addItem(q, q)
        if win.link is not None:
            self.port.setCurrentIndex(max(0, self.port.findData(win.link.port)))
        self.board.setCurrentIndex(max(0, self.board.findData(win.board_type(self.port.currentData()))))
        self.case.setCurrentIndex(self.case.findData(win.case))
        self.signal.setCurrentIndex(SOURCES.index(win._control()))
        self.b_find = QPushButton(T("d_find"))
        self.b_find.clicked.connect(self._find)
        row = QHBoxLayout()
        row.addWidget(self.board, 1)
        row.addWidget(self.b_find)
        f.addRow(T("b_port"), self.port)
        f.addRow(T("b_type"), row)
        f.addRow(T("d_case"), self.case)
        f.addRow(T("d_signal"), self.signal)
        self.text = QLabel(T("d_hint"))
        self.text.setWordWrap(True)
        self.text.setMinimumHeight(64)
        v.addWidget(self.text)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        v.addWidget(self.bar)
        h = QHBoxLayout()
        self.b_go = QPushButton(T("d_go"))
        self.b_go.setStyleSheet("QPushButton{background:#0d9488; color:white; font-weight:700; padding:8px 26px;} QPushButton:disabled{background:#94a3b8;}")
        self.b_go.clicked.connect(self._install)
        self.b_save = QPushButton(T("b_save"))
        self.b_save.clicked.connect(lambda: self._save())
        self.b_close = QPushButton(T("d_close"))
        self.b_close.clicked.connect(self.reject)
        for b in (self.b_go, self.b_save):
            h.addWidget(b)
        h.addStretch(1)
        h.addWidget(self.b_close)
        v.addLayout(h)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._poll)
        self.board.currentIndexChanged.connect(self._changed)
        self.port.currentIndexChanged.connect(self._changed)
        self._changed()

    def _changed(self) -> None:
        other = self.board.currentData() == "other"
        self.b_go.setEnabled(not other and self.port.count() > 0)
        self.b_find.setEnabled(self.port.count() > 0)
        self.text.setText(T("d_other") if other else T("d_hint") if self.port.count() else T("b_search"))

    def _busy(self, on: bool) -> None:
        for w in (self.port, self.board, self.case, self.signal, self.b_find, self.b_go, self.b_save, self.b_close):
            w.setEnabled(not on)

    def _begin(self, kind: str, fn, text: str) -> None:
        self.win.disconnect_board()                                  # the port must be free
        self.win.board_hold = True
        self.kind, self.job = kind, Job(fn)
        self._busy(True)
        self.text.setText(text)
        self.bar.setValue(0)
        self.job.start()
        self.timer.start()

    def _find(self) -> None:
        port = self.port.currentData()
        guess = next((g for dev, _, g in self.win.watch.found if dev == port), ())
        self._begin("find", lambda progress: detect(port, guess), T("d_find_run"))

    def _install(self) -> None:
        a = self.port.currentData(), self.board.currentData(), self.case.currentData(), self.signal.currentData()
        self._begin("install", lambda progress: install(*a, progress), T("d_run"))

    def _poll(self) -> None:
        job = self.job
        self.bar.setValue(int(100 * job.share))
        if not job.done:
            return
        self.timer.stop()
        self._busy(False)
        port = self.port.currentData()
        if self.kind == "find":
            i = self.board.findData(job.result) if job.result else -1
            if i >= 0:
                self.board.setCurrentIndex(i)
            self._changed()
            self.text.setText(T("d_find_ok", b=L(BOARDS[job.result])) if i >= 0 else T("d_find_no"))
            return
        if job.error:
            self.text.setText(T("d_fail", e=job.error))
            return
        self.bar.setValue(100)
        self.text.setText(T("d_ok"))
        self.win.set_board_type(self.board.currentData())
        self.win.board_hold = False
        self.win.connect_board(port)
        QTimer.singleShot(1200, self.accept)

    def _save(self, folder=None) -> None:
        src = sketch_of(self.board.currentData(), self.case.currentData(), self.signal.currentData())
        out = self.win._copy_sketch(src, folder)
        if out is not None:
            self.text.setText(T("d_saved", p=out))

    def done(self, code: int) -> None:  # noqa: A003
        if self.job is not None and not self.job.done:               # never leave a half-written program
            return
        self.win.board_hold = False
        super().done(code)


# =============================================================================== the assistant
CHAT_ICON = {"case1": "glove", "case2": "prosthesis", "how_case1": "glove", "how_case2": "prosthesis", "start": "play", "demo": "play", "resume": "play", "stop": "stop",
             "pause": "stop", "estop": "alert", "safety": "alert", "pdf": "doc", "export_all": "doc", "folder": "doc", "results": "doc", "faster": "gear", "slower": "gear",
             "stronger": "gear", "weaker": "gear", "tune": "gear", "defaults": "gear", "sig_eeg": "pulse", "sig_emg": "pulse", "sig_both": "pulse", "how_eeg": "pulse",
             "how_emg": "pulse", "how_both": "pulse", "boards": "chip", "more_boards": "chip", "no_board": "chip", "how_board": "chip", "esp32": "chip", "esp32s3": "chip",
             "esp8266": "chip", "uno": "chip", "nano": "chip", "mega": "chip", "leonardo": "chip", "pico": "chip"}


class ChatBox(QFrame):
    """Window of "Nabd": the person writes or presses a button, the program answers and does it. No internet."""

    def __init__(self, win) -> None:
        super().__init__(win)
        self.win = win
        self.history: list = []                                  # (who, text)
        self.setObjectName("chat")
        th = TH()
        self.setStyleSheet(f"QFrame#chat{{background:{th['panel']}; border:2px solid #0d9488; border-radius:14px;}}")
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 12)
        v.setSpacing(8)
        h = QHBoxLayout()
        face = QLabel()
        face.setPixmap(pixmap("pulse", 40))
        h.addWidget(face)
        names = QVBoxLayout()
        names.setSpacing(0)
        title = QLabel(T("as_title"))
        title.setStyleSheet("font-weight:800; font-size:17px; color:#0d9488;")
        sub = QLabel(T("as_sub"))
        sub.setStyleSheet(f"font-size:12px; color:{th['muted']};")
        names.addWidget(title)
        names.addWidget(sub)
        h.addLayout(names, 1)
        x = QPushButton("\u2715")
        x.setFixedSize(30, 30)
        x.clicked.connect(self.hide)
        h.addWidget(x)
        v.addLayout(h)
        self.view = QScrollArea()
        self.view.setWidgetResizable(True)
        self.view.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        self.lay = QVBoxLayout(body)
        self.lay.setSpacing(8)
        self.lay.addStretch(1)                                    # messages start at the top
        self.view.setWidget(body)
        v.addWidget(self.view, 1)
        self.view.verticalScrollBar().rangeChanged.connect(lambda _, hi: self.view.verticalScrollBar().setValue(hi))
        self.buttons = QGridLayout()
        v.addLayout(self.buttons)
        h = QHBoxLayout()
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(T("as_type"))
        self.edit.setMinimumHeight(34)
        self.edit.returnPressed.connect(lambda: self.ask(self.edit.text()))
        send = QPushButton(T("as_send"))
        send.setStyleSheet("background:#0d9488; color:white; font-weight:700;")
        send.clicked.connect(lambda: self.ask(self.edit.text()))
        h.addWidget(self.edit, 1)
        h.addWidget(send)
        v.addLayout(h)

    def _bubble(self, text: str, mine: bool) -> None:
        self.history.append(("you" if mine else "nabd", text))
        lb = QLabel(text)
        lb.setTextFormat(Qt.PlainText)
        lb.setWordWrap(True)
        lb.setStyleSheet(f"background:{'#0d9488' if mine else TH()['bg']}; color:{'white' if mine else TH()['fg']}; border-radius:10px; padding:8px 10px; font-size:13px;")
        h = QHBoxLayout()
        if mine:
            h.addStretch(1)
        else:
            face = QLabel()
            face.setPixmap(pixmap("pulse", 26))
            h.addWidget(face, 0, Qt.AlignTop)
        h.addWidget(lb, 6)
        if not mine:
            h.addStretch(1)
        self.lay.insertLayout(self.lay.count() - 1, h)

    def say(self, text: str, buttons=()) -> None:
        self._bubble(text, False)
        while self.buttons.count():
            w = self.buttons.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        row = col = 0
        half = (self.width() if self.width() > 300 else 470) // 2 - 22
        for key in buttons:
            b = QPushButton(assistant.BUTTONS[key][SET["lang"] == "ar"])
            b.setStyleSheet("QPushButton{border:1px solid #0d9488; border-radius:13px; padding:5px 8px; font-weight:600; text-align:center;} QPushButton:hover{background:#0d9488; color:white;}")
            b.setIcon(icon(CHAT_ICON.get(key, "help")))
            b.setIconSize(QSize(20, 20))
            b.setMinimumHeight(34)
            b.clicked.connect(lambda _=False, k=key: self.press(k))
            wide = b.sizeHint().width() > half                    # a long name gets a whole row, so it is never cut
            if wide and col:
                row, col = row + 1, 0
            self.buttons.addWidget(b, row, col, 1, 2 if wide else 1)
            col += 2 if wide else 1
            if col >= 2:
                row, col = row + 1, 0

    def greet(self) -> None:
        self.say(assistant.answer("hello", SET["lang"]), assistant.INTENTS["hello"][3])

    def press(self, key: str) -> None:
        self._bubble(assistant.BUTTONS[key][SET["lang"] == "ar"], True)
        self._do(key, None)

    def ask(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        self.edit.clear()
        self._bubble(text, True)
        intent, _, n = self.win.nabd.understand(text)
        self._do(intent, n)

    def _do(self, intent: str, n) -> None:
        lang = SET["lang"]
        reply, buttons = self.win.command(intent, n)
        if lang != SET["lang"]:                                  # the language was changed: a new window, same words
            old, self.win.chat = self, None
            self.win.toggle_chat()
            self.win.chat.say(reply, buttons)
            old.hide()
            old.deleteLater()
            return
        self.say(reply, buttons)


# =============================================================================== widgets
class Badge(QLabel):
    def __init__(self) -> None:
        super().__init__("-")
        self.setAlignment(Qt.AlignCenter)
        self.setFont(QFont("Arial", 15, QFont.Bold))
        self.setMinimumHeight(46)
        self.set_state("-", "#6b7280", "init")

    def set_state(self, name: str, color: str, mode: str, emg: float | None = None) -> None:
        sn = T("state_" + name) if name in ("Relaxed", "Focused", "Sleepy") else name
        md = L(mode)
        text = T("badge", s=sn, m=md)
        self.setText(text if emg is None else f"EMG:  {100 * emg:.0f} %      |      " + text.split("|")[1].strip())
        self.setStyleSheet(f"background:{color}; color:white; border-radius:8px; padding:6px;")


LOGOS_B64 = {
    "university_logo": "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",
    "faculty_logo": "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",
    "department_logo": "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",
}


def find_logo(stem: str):
    """Return the path of 08_GUI/icons/<stem>.(png|jpg|jpeg) or None. Drop 'department_logo.png' there to show it."""
    for ext in ("png", "jpg", "jpeg"):
        p = HERE / "icons" / f"{stem}.{ext}"
        if p.exists():
            return p
    return None


def about_html() -> str:
    ar = SET["lang"] == "ar"; info = INFO_AR if ar else INFO
    lab = {"University": "الجامعة", "Faculty": "الكلية", "Department": "القسم", "Course": "المقرر", "Supervisor": "المشرف", "Team": "فريق العمل", "Date": "التاريخ"} if ar else {k: k for k in INFO}
    rows = "<br>".join(f"<b>{lab[k]}:</b> {info[k]}" for k in INFO)
    return (f"<h2 style='color:{TH()['accent']}'>{project_title()}</h2><p><i>{L(PROJECT_SUBTITLE)}</i></p><p>{rows}</p>" + T("about_txt"))


def logo_label(stem: str, height: int, slot_w: int) -> QLabel:
    lg = QLabel()
    lg.setFixedWidth(slot_w)
    lg.setAlignment(Qt.AlignCenter)
    p = find_logo(stem)
    pm = QPixmap(str(p)) if p is not None else QPixmap()
    if pm.isNull() and stem in LOGOS_B64:           # logos are embedded in this file
        import base64 as _b64
        pm.loadFromData(_b64.b64decode(LOGOS_B64[stem]))
    if not pm.isNull():
        lg.setPixmap(pm.scaledToHeight(height, Qt.SmoothTransformation))
    return lg


CHOICE_ICON = {"en": "en", "ar": "ar", "light": "sun", "dark": "moon"}
CASE_ICON = {1: "glove", 2: "prosthesis"}


def settings_bar(on_settings) -> QFrame:
    """Big, clearly visible Language / Theme controls (used on the welcome page)."""
    th = TH()
    fr = QFrame()
    fr.setStyleSheet(f"QFrame#bar{{background:{th['panel']}; border:2px solid #0d9488; border-radius:12px;}} QLabel{{color:{th['fg']}; font-size:15px; font-weight:700; border:none; background:transparent;}}"
                     f"QComboBox{{min-height:34px; min-width:140px; font-size:15px; font-weight:700; padding:2px 10px; border:2px solid {th['grid']}; border-radius:8px;}}")
    fr.setObjectName("bar")
    h = QHBoxLayout(fr)
    for label, key, items, cur in ((T("language"), "lang", [("English", "en"), ("العربية", "ar")], SET["lang"]),
                                   (T("theme"), "theme", [(T("light"), "light"), (T("dark"), "dark")], SET["theme"])):
        h.addWidget(QLabel(label))
        cb = QComboBox()
        for txt, val in items:
            cb.addItem(icon(CHOICE_ICON[val]), txt, val)
        cb.setIconSize(QSize(24, 24))
        cb.setCurrentIndex([x[1] for x in items].index(cur))
        cb.currentIndexChanged.connect(lambda _i, k=key, c=cb: on_settings(k, c.currentData()))
        h.addWidget(cb)
    return fr


class SettingsDialog(QDialog):
    """Settings opened from the gear button on the GUI page: language, theme, font size, plot history, feature table, default replay speed."""

    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.setWindowTitle(T("settings"))
        self.setMinimumWidth(380)
        f = QFormLayout(self)
        def combo(items, cur):
            cb = QComboBox()
            for txt, val in items:
                if val in CHOICE_ICON:
                    cb.addItem(icon(CHOICE_ICON[val]), txt, val)
                else:
                    cb.addItem(txt, val)
            cb.setIconSize(QSize(22, 22))
            cb.setCurrentIndex([x[1] for x in items].index(cur))
            return cb
        self.c_lang = combo([("English", "en"), ("العربية", "ar")], SET["lang"])
        self.c_theme = combo([(T("light"), "light"), (T("dark"), "dark")], SET["theme"])
        self.c_font = combo([(T("small"), 9), (T("medium"), 10), (T("large"), 12)], SET["font"])
        self.c_hist = combo([("10", 10), ("30", 30), ("60", 60)], SET["hist"])
        self.c_speed = combo([("1x", 0), ("2x", 1), ("5x", 2), ("10x", 3)], SET["speed"])
        self.k_feats = QCheckBox(T("feats"))
        self.k_feats.setChecked(SET["feats"])
        f.addRow(T("language"), self.c_lang)
        f.addRow(T("theme"), self.c_theme)
        f.addRow(T("fontsize"), self.c_font)
        f.addRow(T("hist"), self.c_hist)
        f.addRow(T("speed_def"), self.c_speed)
        f.addRow(self.k_feats)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(T("apply"))
        bb.button(QDialogButtonBox.Cancel).setText(T("cancel"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def values(self) -> dict:
        return {"lang": self.c_lang.currentData(), "theme": self.c_theme.currentData(), "font": self.c_font.currentData(),
                "hist": self.c_hist.currentData(), "speed": self.c_speed.currentData(), "feats": self.k_feats.isChecked()}


# ------------------------------------------------------------------ last session of each device (shown on the welcome page)
def last_sessions() -> dict:
    try:
        d = json.loads((DATA_DIR / "last_session.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def load_settings() -> None:
    try:
        d = json.loads((DATA_DIR / "settings.json").read_text(encoding="utf-8"))
        ok = {"lang": ("en", "ar"), "theme": ("light", "dark"), "font": (9, 10, 12), "hist": (10, 30, 60), "speed": (0, 1, 2, 3), "feats": (True, False)}
        SET.update({k: d[k] for k in ok if d.get(k) in ok[k]})
        SESSION.update({k: str(d.get("session", {}).get(k, v)) for k, v in SESSION.items()})
        SET["auto_install"] = d.get("auto_install") is not False
        HAND.update({k: min(max(float(d.get("hand", {}).get(k, v)), HAND_RANGE[k][0]), HAND_RANGE[k][1]) for k, v in HAND_DEFAULT.items()})
    except (OSError, ValueError, AttributeError):
        pass


def save_settings() -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "settings.json").write_text(json.dumps({**SET, "hand": HAND, "session": {k: SESSION[k] for k in ("operator", "reviewer")}}, indent=1, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def save_session(case: int, **values) -> None:
    d = last_sessions()
    d[str(case)] = values
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "last_session.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    except OSError:                                              # read-only folder: the program works without it
        pass


MODELS: dict = {}


def hand_model(case: int) -> Hand3D:
    """3D model of a device, loaded once."""
    if case not in MODELS:
        MODELS[case] = Hand3D(SOFTWARE / "models3d" / CASES[case]["model"])
    return MODELS[case]


def rgba_pixmap(a: np.ndarray, ratio: float = 1.0) -> QPixmap:
    pm = QPixmap.fromImage(QImage(a.tobytes(), a.shape[1], a.shape[0], 4 * a.shape[1], QImage.Format_RGBA8888))
    pm.setDevicePixelRatio(ratio)
    return pm


def estop_button(size: int) -> QPushButton:
    b = QPushButton(T("estop_btn"))
    b.setCheckable(True)
    b.setToolTip(T("estop_tip"))
    b.setFocusPolicy(Qt.NoFocus)
    b.setStyleSheet(f"QPushButton{{background:#dc2626; color:white; font-weight:800; font-size:{size}px; border:3px solid #991b1b; border-radius:10px; padding:2px 10px;}}"
                    f"QPushButton:hover{{background:#b91c1c;}} QPushButton:checked{{background:#fde047; color:#7f1d1d; border-color:#dc2626; font-size:{int(size * .78)}px;}}")
    return b


class Gauge(QWidget):
    """Horizontal bar with a large value on the left and a short remark on the right."""

    def __init__(self, height: int = 34, size: int = 11) -> None:
        super().__init__()
        self.setFixedHeight(height)
        self.font_ = QFont("Arial", size, QFont.Bold)
        self.v, self.left, self.right, self.color = 0.0, "", "", QColor("#0d9488")

    def set(self, v: float, left: str, right: str, color) -> None:
        c = QColor(color) if isinstance(color, str) else QColor.fromRgbF(*(float(k) for k in color))
        new = (min(1.0, max(0.0, float(v))), left, right, c)
        if new != (self.v, self.left, self.right, self.color):
            self.v, self.left, self.right, self.color = new
            self.update()

    def paintEvent(self, _ev) -> None:  # noqa: N802
        th, q = TH(), QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 8, 8)
        q.fillPath(path, QColor(th["bg"]))
        q.setClipPath(path)
        w = r.width() * self.v
        rtl = self.layoutDirection() == Qt.RightToLeft
        c = QColor(self.color)
        c.setAlpha(150)
        q.fillRect(QRectF(r.right() - w if rtl else r.left(), r.top(), w, r.height()), c)
        q.setClipping(False)
        q.setPen(QPen(QColor(th["grid"]), 1))
        q.drawPath(path)
        q.setPen(QColor(th["fg"]))
        q.setFont(self.font_)
        t = r.adjusted(12, 0, -12, 0)
        q.drawText(t, Qt.AlignVCenter | (Qt.AlignRight if rtl else Qt.AlignLeft), self.left)
        fm = q.fontMetrics()
        if fm.horizontalAdvance(self.left) + fm.horizontalAdvance(self.right) + 16 < t.width():
            q.drawText(t, Qt.AlignVCenter | (Qt.AlignLeft if rtl else Qt.AlignRight), self.right)


class HandView(QWidget):
    """3D hand. Drag = turn, right button = move, wheel = zoom, double click = first view.
    The colour of each finger shows its fingertip force: green = touch, yellow = half of the limit, red = at the limit."""

    def __init__(self, big: bool = False) -> None:
        super().__init__()
        self.big, self.case = big, 1
        self.x, self.f, self.lim, self.obj = np.zeros(5), np.zeros(5), 1.0, True
        self._key, self._pm, self._mouse = None, None, None
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("" if big else T("turn"))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        h = QHBoxLayout()
        h.addStretch(1)
        th = TH()
        for key in ("v_main", "v_back", "v_palm", "v_side"):
            b = QPushButton(T(key))
            b.setCursor(Qt.ArrowCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet(f"QPushButton{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:6px; padding:{'6px 16px' if big else '3px 9px'}; font-size:{18 if big else 12}px;}} QPushButton:hover{{border-color:#0d9488;}}")
            b.clicked.connect(lambda _=False, k=key: self.look(k))
            h.addWidget(b)
        lay.addLayout(h)
        lay.addStretch(1)

    def set_case(self, case: int) -> None:
        self.case = case
        self.look("v_main")

    def set_pose(self, x, force, limit: float, show_object: bool) -> None:
        self.x, self.f, self.lim, self.obj = np.asarray(x, float), np.asarray(force, float), float(limit), bool(show_object)
        if self._state() != self._key:
            self.update()

    def look(self, key: str) -> None:
        hand_model(self.case).reset_view(*CASES[self.case]["views"].get(key, ()))
        self.update()

    def _state(self) -> tuple:
        m = hand_model(self.case)
        return (self.case, self.width(), self.height(), self.obj, tuple(np.round(self.x, 3)), tuple(np.round(self.f / self.lim, 2)), tuple(np.round(m.R, 4).ravel()), m.zoom, tuple(m.pan), SET["theme"], SET["lang"])

    # ---- mouse
    def mousePressEvent(self, ev) -> None:  # noqa: N802
        self._mouse = ev.pos()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseReleaseEvent(self, _ev) -> None:  # noqa: N802
        self._mouse = None
        self.setCursor(Qt.OpenHandCursor)

    def mouseMoveEvent(self, ev) -> None:  # noqa: N802
        if self._mouse is None:
            return
        d, self._mouse = ev.pos() - self._mouse, ev.pos()
        m = hand_model(self.case)
        if ev.buttons() & Qt.RightButton:
            m.pan += (d.x(), d.y())
        else:
            m.rotate(d.x(), d.y())
        self.update()

    def mouseDoubleClickEvent(self, _ev) -> None:  # noqa: N802
        self.look("v_main")

    def wheelEvent(self, ev) -> None:  # noqa: N802
        hand_model(self.case).set_zoom(1.0015 ** ev.angleDelta().y())
        self.update()

    # ---- picture
    def paintEvent(self, _ev) -> None:  # noqa: N802
        th, W, H = TH(), self.width(), self.height()
        foot = 84 if self.big else 56
        key = self._state()
        if key != self._key:
            k = min(self.devicePixelRatioF(), 2.0)
            m = hand_model(self.case)
            pan, m.pan = m.pan, m.pan * k
            self._pm = rgba_pixmap(m.render(int(W * k), int((H - foot) * k), self.x, self.f / self.lim, self.obj), k)
            m.pan, self._key = pan, key
        q = QPainter(self)
        q.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)
        g = QLinearGradient(0, 0, 0, H)
        for p, c in ((0, "#ffffff"), (1, "#e2e8f0")) if SET["theme"] == "light" else ((0, "#64748b"), (1, "#334155")):
            g.setColorAt(p, QColor(c))
        q.fillPath(path, g)
        q.setClipPath(path)
        q.drawPixmap(0, 0, self._pm)
        # force of each finger
        q.setClipping(False)
        q.fillRect(QRectF(1, H - foot, W - 2, foot - 6), QColor(th["panel"]))
        q.setPen(QPen(QColor(th["grid"]), 1))
        q.drawPath(path)
        q.setLayoutDirection(Qt.LeftToRight)                     # "2.9 N" also on the Arabic screen
        w = W / 5.0
        order = range(4, -1, -1) if self.layoutDirection() == Qt.RightToLeft else range(5)
        f1, f2 = QFont("Arial", 13 if self.big else 8), QFont("Arial", 17 if self.big else 10, QFont.Bold)
        for n, i in enumerate(order):
            ratio, x0 = self.f[i] / self.lim, n * w + 8
            q.setFont(f1)
            q.setPen(QColor(th["muted"]))
            q.drawText(QRectF(x0, H - foot + 3, w - 16, foot * .3), Qt.AlignCenter, T("f_" + FINGERS[i]))
            q.setFont(f2)
            q.setPen(QColor(th["fg"]))
            q.drawText(QRectF(x0, H - foot + 3 + foot * .28, w - 16, foot * .36), Qt.AlignCenter, f"{self.f[i]:.1f} N")
            bar = QRectF(x0, H - foot * .23, w - 16, 6)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(th["grid"]))
            q.drawRoundedRect(bar, 3, 3)
            if ratio > 0.005:
                q.setBrush(QColor.fromRgbF(*force_color(ratio)))
                q.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * min(1.0, ratio), 6), 3, 3)
        # colour scale
        s = 1.5 if self.big else 1.0
        x0, y0, h = 14 * s, 48 * s, 90 * s
        g = QLinearGradient(QPointF(0, y0 + h), QPointF(0, y0))
        for p in np.linspace(0, 1, 9):
            g.setColorAt(float(p), QColor.fromRgbF(*force_color(float(p))))
        q.setBrush(g)
        q.drawRoundedRect(QRectF(x0, y0, 8 * s, h), 3, 3)
        q.setFont(f1)
        q.setPen(QColor("#334155" if SET["theme"] == "light" else "#e2e8f0"))
        q.drawText(QPointF(x0 + 13 * s, y0 + 9 * s), T("limit"))
        q.drawText(QPointF(x0 + 13 * s, y0 + h), T("touch"))
        if not self.big and W > 330:
            w_ = q.fontMetrics().horizontalAdvance(T("turn")) + 20
            box = QRectF((W - w_) / 2, H - foot - 24, w_, 19)
            c = QColor(th["panel"])
            c.setAlpha(205)
            pen = q.pen()
            q.setPen(Qt.NoPen)
            q.setBrush(c)
            q.drawRoundedRect(box, 9, 9)
            q.setPen(pen if SET["theme"] == "light" else QColor(th["fg"]))
            q.drawText(box, Qt.AlignCenter, T("turn"))


class WelcomePage(QWidget):
    """Page 1: logos, project lines and one card per device (picture, last session, Start and Demo buttons)."""

    def __init__(self, on_start, on_demo, on_settings, last: dict, on_body=None) -> None:
        super().__init__()
        th = TH()
        lang = SET["lang"]
        self.setObjectName("welcome")
        self.setStyleSheet(f"QWidget#welcome{{background:{th['bg']};}}")
        v = QVBoxLayout(self)
        v.setContentsMargins(36, 18, 36, 18)
        top = QHBoxLayout()
        for stem, w in (("university_logo", 118), ("faculty_logo", 98), ("department_logo", 98)):
            top.addWidget(logo_label(stem, 86, w))
        top.addStretch(1)
        top.addWidget(settings_bar(on_settings))
        v.addLayout(top)
        v.addStretch(1)
        lines = WELCOME_LINES_AR if lang == "ar" else WELCOME_LINES_EN
        for txt, size, bold, col in ((lines[0], 25, True, th["accent"]), ("   |   ".join(lines[1:3]), 15, True, th["fg"]), (lines[-1], 13, False, th["muted"])):
            lb = QLabel(txt)
            lb.setAlignment(Qt.AlignCenter)
            lb.setWordWrap(True)
            lb.setFont(QFont("Arial", size, QFont.Bold if bold else QFont.Normal))
            lb.setStyleSheet(f"color:{col};")
            v.addWidget(lb)
        v.addSpacing(18)
        row = QHBoxLayout()
        row.setSpacing(30)
        row.addStretch(1)
        for case in sorted(CASES):
            row.addWidget(self._card(case, last.get(str(case)), on_start, on_demo))
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(1)
        self.board = QLabel()                                    # state of the USB board
        self.board.setAlignment(Qt.AlignCenter)
        self.board.setMinimumHeight(36)
        v.addWidget(self.board)
        v.addSpacing(6)
        if on_body is not None:
            self.b_body = QPushButton("  " + bodymode.TEXT[lang]["button"])
            self.b_body.setIcon(icon("pulse"))
            self.b_body.setIconSize(QSize(26, 26))
            self.b_body.setMinimumSize(420, 46)
            self.b_body.setStyleSheet("QPushButton{background:#1d4ed8; color:white; font-size:18px; font-weight:700; border-radius:10px; padding:4px 24px;} QPushButton:hover{background:#111827;}")
            self.b_body.clicked.connect(lambda _=False: on_body())
            v.addWidget(self.b_body, 0, Qt.AlignHCenter)
        hint = QLabel(T("welcome_hint"))
        hint.setAlignment(Qt.AlignCenter)
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color:{th['muted']}; font-size:14px;")
        v.addWidget(hint)

    def _card(self, case: int, last, on_start, on_demo) -> QFrame:
        th, cp, lang = TH(), CASES[case], SET["lang"]
        col = cp["color"]
        fr = QFrame()
        fr.setObjectName("card")
        fr.setFixedWidth(500)
        fr.setStyleSheet(f"QFrame#card{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:16px;}} QFrame#card:hover{{border:2px solid {col};}} QLabel{{background:transparent; border:none;}}")
        v = QVBoxLayout(fr)
        v.setContentsMargins(18, 14, 18, 18)
        v.setSpacing(8)
        m = hand_model(case)
        keep = m.R, m.zoom, m.pan
        m.reset_view()
        m.zoom = 1.22
        x = np.full(5, 0.52 if case == 1 else 0.85)
        k = 2.0
        pic = QLabel()
        pic.setAlignment(Qt.AlignCenter)
        pic.setPixmap(rgba_pixmap(m.render(int(460 * k), int(250 * k), x, np.zeros(5), True), k))
        pic.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ffffff,stop:1 #e2e8f0); border-radius:10px;" if SET["theme"] == "light" else
                          "background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #64748b,stop:1 #334155); border-radius:10px;")
        m.R, m.zoom, m.pan = keep
        v.addWidget(pic)
        name = QLabel(CASE_NAMES[case][lang].split(" (")[0])
        name.setFont(QFont("Arial", 19, QFont.Bold))
        name.setStyleSheet(f"color:{th[f'c{case}']};")
        text = QLabel(cp["card_" + lang])
        text.setWordWrap(True)
        text.setMinimumHeight(44)
        text.setStyleSheet("font-size:14px;")
        for w in (name, text):
            v.addWidget(w)
        v.addWidget(self._last(last))
        h = QHBoxLayout()
        for txt, sub, fn, css, stretch in (("\u25B6  " + T("start_btn"), T("start_sub"), on_start, f"background:{col}; color:white; border:2px solid {col};", 1),
                                           (T("demo_btn"), T("demo_sub"), on_demo, f"background:{th['panel']}; color:{th['fg']}; border:2px solid {col};", 1)):
            b = QPushButton(txt)
            b.setMinimumHeight(48)
            b.setStyleSheet(f"QPushButton{{{css} font-size:17px; font-weight:700; border-radius:10px;}} QPushButton:hover{{background:#111827; color:white; border-color:#111827;}}")
            b.clicked.connect(lambda _=False, f=fn: f(case))
            note = QLabel(sub)
            note.setAlignment(Qt.AlignCenter)
            note.setStyleSheet(f"color:{th['muted']}; font-size:12px;")
            c = QVBoxLayout()
            c.setSpacing(3)
            c.addWidget(b)
            c.addWidget(note)
            h.addLayout(c, stretch)
        v.addLayout(h)
        return fr

    def _last(self, last) -> QFrame:
        """Small table with the last run of the device."""
        th = TH()
        fr = QFrame()
        fr.setObjectName("last")
        fr.setMinimumHeight(74)
        fr.setStyleSheet(f"QFrame#last{{background:{th['bg']}; border-radius:9px;}}")
        g = QGridLayout(fr)
        g.setContentsMargins(12, 7, 12, 8)
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(1)
        head = QLabel(T("last"))
        head.setStyleSheet("font-size:13px; font-weight:700;")
        g.addWidget(head, 0, 0, 1, 2)
        if not last:
            lb = QLabel(T("no_last"))
            lb.setStyleSheet(f"color:{th['muted']}; font-size:13px;")
            g.addWidget(lb, 1, 0, 2, 4)
            return fr
        when = QLabel(f"\u200e{last.get('time', '-')}\u200e")
        when.setStyleSheet(f"color:{th['muted']}; font-size:12px;")
        g.addWidget(when, 0, 2, 1, 2, Qt.AlignRight | Qt.AlignVCenter)
        cells = (("l_control", last.get("control", "-")), ("l_grasps", str(last.get("grasps", "-"))), ("l_force", f"{last.get('force', 0):.2f} N"), ("l_duration", f"{last['duration']:.0f} s" if "duration" in last else "-"))
        for k, (key, val) in enumerate(cells):
            a, b = QLabel(f"\u200e{val}\u200e"), QLabel(T(key))
            a.setStyleSheet("font-size:15px; font-weight:700;")
            b.setStyleSheet(f"color:{th['muted']}; font-size:11px;")
            for r, w in ((1, a), (2, b)):
                w.setAlignment(Qt.AlignCenter)
                g.addWidget(w, r, k)
        return fr


class PresentPage(QWidget):
    """Presentation mode (F11): the hand, the state, closure and pressure, two plots and a large E-STOP. Uses the engine and the controls of the main window."""

    def __init__(self, win) -> None:
        super().__init__()
        self.win, th = win, TH()
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 14, 24, 16)
        v.setSpacing(12)
        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setFont(QFont("Arial", 27, QFont.Bold))
        top.addWidget(logo_label("university_logo", 58, 80))
        top.addWidget(logo_label("faculty_logo", 58, 66))
        top.addWidget(self.title, 1)
        self.big = f"QPushButton{{background:{th['panel']}; color:{th['fg']}; border:2px solid {th['grid']}; border-radius:10px; font-size:18px; font-weight:700; padding:8px 16px;}} QPushButton:hover{{border-color:#0d9488;}} QPushButton:disabled{{color:{th['muted']};}} QPushButton:checked{{background:#0d9488; color:white; border-color:#0d9488;}}"
        top.addWidget(self._button(T("exit_present"), win._toggle_present))
        v.addLayout(top)
        mid = QHBoxLayout()
        mid.setSpacing(16)
        self.view = HandView(big=True)
        mid.addWidget(self.view, 11)
        right = QVBoxLayout()
        right.setSpacing(12)
        self.state = QLabel("-")
        self.state.setAlignment(Qt.AlignCenter)
        self.state.setFont(QFont("Arial", 25, QFont.Bold))
        self.state.setMinimumHeight(104)
        self.state.setMinimumWidth(420)
        right.addWidget(self.state)
        self.bar_q, self.bar_p = Gauge(70, 22), Gauge(70, 22)
        right.addWidget(self.bar_q)
        right.addWidget(self.bar_p)
        self.fig = Figure(figsize=(6, 5), tight_layout=True)
        self.ax = list(self.fig.subplots(2, 1))
        self.lines = [a.plot([], [], lw=2.4)[0] for a in self.ax]
        self.lim = self.ax[1].axhline(1, color="#dc2626", ls="--", lw=1.8)
        self.canvas = FigureCanvas(self.fig)
        right.addWidget(self.canvas, 1)
        mid.addLayout(right, 10)
        v.addLayout(mid, 1)
        low = QHBoxLayout()
        low.setSpacing(12)
        low.addWidget(self._button("\u25B6  " + T("start"), win._start))
        self.b_pause, self.b_stop = self._button(T("pause"), win._pause), self._button("\u25A0  " + T("stop"), win._stop)
        low.addWidget(self.b_pause)
        low.addWidget(self.b_stop)
        low.addWidget(self._button(T("demo_btn"), win._demo_start))
        low.addSpacing(18)
        self.b_ctl = []
        for i, c in enumerate(SOURCES):
            b = self._button(c, lambda i=i: win.cmb_ctl.setCurrentIndex(i))
            b.setCheckable(True)
            self.b_ctl.append(b)
            low.addWidget(b)
        low.addSpacing(18)
        low.addWidget(self._button(T("next_dev"), lambda: win._set_case(3 - win.case)))
        low.addSpacing(18)
        self.btn_estop = estop_button(30)
        self.btn_estop.setFixedHeight(72)
        self.btn_estop.setMinimumWidth(230)
        self.btn_estop.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_estop.toggled.connect(win._set_estop)
        low.addWidget(self.btn_estop)
        v.addLayout(low)

    def _button(self, txt: str, fn) -> QPushButton:
        b = QPushButton(txt)
        b.setMinimumHeight(58)
        b.setFocusPolicy(Qt.NoFocus)
        b.setStyleSheet(self.big)
        b.clicked.connect(lambda _=False: fn())
        return b

    def setup(self) -> None:
        """Take the device, the control signal and the theme of the main window."""
        w, th = self.win, TH()
        cp = CASES[w.case]
        self.title.setText(CASE_NAMES[w.case][SET["lang"]].split(" (")[0])
        self.title.setStyleSheet(f"color:{th[f'c{w.case}']};")
        if self.view.case != w.case:
            self.view.set_case(w.case)
        ctl = w._control()
        for b, c in zip(self.b_ctl, SOURCES):
            b.setChecked(c == ctl)
        self.kind = "U" if ctl == "EMG" else "st" if w.cmb_src.currentIndex() == 1 else "eeg"
        a, f = self.ax
        w._style_axes(self.fig, self.ax)
        a.set_ylabel(L({"U": "EMG command", "st": "mental state", "eeg": "EEG [V]"}[self.kind]))
        if self.kind == "st":
            a.set_yticks([0, 1, 2])
            a.set_yticklabels([L(STATE_NAMES[k]) for k in range(3)])
            a.set_ylim(-0.4, 2.4)
        else:
            a.yaxis.set_major_locator(AutoLocator())
            a.yaxis.set_major_formatter(ScalarFormatter())
            a.set_ylim(-0.05, 1.25)
        f.set_ylabel(L("grip force [N]"))
        f.set_xlabel(L("time [s]"))
        f.set_ylim(-0.03 * cp["fax"], cp["fax"])
        for x in self.ax:
            x.tick_params(labelsize=14)
            x.xaxis.label.set_size(14)
            x.yaxis.label.set_size(14)
        self.lines[0].set_color({"U": "#d97706", "st": "#0d9488", "eeg": th["eeg"]}[self.kind])
        self.lines[0].set_drawstyle("steps-post" if self.kind == "st" else "default")
        self.lines[0].set_linewidth(1.2 if self.kind == "eeg" else 2.4)
        self.lines[1].set_color(th[f"c{w.case}"])

    def set_state(self, badge: QLabel) -> None:
        self.state.setText("\n".join(p.strip() for p in badge.text().split("|")))
        self.state.setStyleSheet(badge.styleSheet())

    def update_plots(self) -> None:
        w, e = self.win, self.win.eng
        h, a = w.hist, self.ax[0]
        self.lim.set_ydata([e.params.N_limit] * 2)
        t = np.fromiter(h["t"], float)
        end = max(SET["hist"], t[-1] if t.size else 0.0)
        self.lines[1].set_data(t, np.fromiter(h["F"], float))
        self.ax[1].set_xlim(end - SET["hist"], end)
        if self.kind == "eeg":
            y = np.fromiter(w.eeg, float)
            self.lines[0].set_data(np.arange(y.size) / e.fs, y)
            a.set_xlim(0, max(EEG_SHOW_S, y.size / e.fs))
            if y.size:
                pad = max(0.02, 0.1 * float(np.ptp(y)))
                a.set_ylim(float(y.min()) - pad, float(y.max()) + pad)
        else:
            self.lines[0].set_data(t, np.fromiter(h[self.kind], float))
            a.set_xlim(end - SET["hist"], end)
        self.canvas.draw_idle()


EXPORT_NAMES = {"pdf": "Run_Report.pdf", "xlsx": "Run_Report.xlsx", "csv": "Run_Data.csv", "png": "Run_Report.png"}


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(project_title())
        self.setWindowIcon(QIcon(str(HERE / "icons" / "app_icon.png")))
        self.resize(1480, 900)
        self.setMinimumSize(1100, 700)
        self.case = 1
        self.eng = Engine(1)
        self.rec = None
        self.rec_i = 0
        self.running = False
        self.paused = self.stopped = self._stored = False       # stopped: ended with Stop, the plots stay on the screen
        self._opening = 0.0                                      # seconds left to open the hand after Stop
        self._board_stopped = False                              # Stop also stopped the motors of the board
        self.link: BoardLink | None = None                       # connected board
        self.link_ready = False                                  # its program is known and the run may start
        self.board_hold = False                                  # the port is in use by the installer
        self.board_kind = "auto"                                 # type chosen by the user
        self.job: Job | None = None                              # code being installed on a board by the program itself
        self._installed: set = set()                             # ports that got their code since they were plugged in (no loops)
        self._pulled: dict = {}                                  # port: time it was last seen
        self.tune: dict | None = None                            # recording for the AI settings
        self.ai = AutoSettings()
        self.nabd = assistant.Assistant()
        self.chat = None                                         # window of the assistant
        self.body, self.tune_ok = None, None                     # live test with a sensor on the own body
        self._ports: dict = {}                                   # port: guesses, as at the last look
        self._board_text = ("none", "")
        self._estop_board, self._estop_t, self._t_emg = False, 0.0, 0.0
        self._board_label, self._emg_real = "-", False           # printed in the exported files
        self.eeg_in: deque = deque(maxlen=20000)
        self.emg_in: deque = deque(maxlen=20000)
        self.watch = PortWatch()
        self.events: list = []                                   # (time, English text) of this run, for the exports
        self.eeg = deque(maxlen=int(EEG_SHOW_S * 250))
        self.eeg_full: deque = deque(maxlen=400000)
        self.runs: list = []                                     # finished runs of this session (page "Runs")
        self._fault = "f_none"
        self._demo_stop = False
        self._seen_run: dict = {}                                # the same of the stored run
        self._run_stamp = ""                                     # start time of the run, name of its export folder
        self._seen: dict = {}                                    # control signals and test conditions met during the run
        self.hist = {k: deque() for k in ("t", "q", "ref", "F", "R", "U", "st")}    # window shown on the plots
        self.full = {k: deque(maxlen=360000) for k in (*self.hist, "N", "P", "S", "V", "mode", "state")}      # whole run (up to 1 h), used by the exports
        self.tick_n = 0
        self._acc = 0.0
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.gui_page = None
        self.welcome = None
        self.present = None
        self._needs = ""
        self._src_eeg = 0                                        # data source to go back to when EMG is switched off
        self._build()
        self._apply_case_widgets()
        self.stack.addWidget(self.gui_page)
        self._make_present()
        self._make_welcome()
        self.stack.setCurrentWidget(self.welcome)
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self._refresh_recordings()
        self._on_source()
        self._on_control()
        self.watch.start()
        self.scan_timer = QTimer(self)
        self.scan_timer.setInterval(400)
        self.scan_timer.timeout.connect(self._scan)
        self.scan_timer.start()
        self.b_nabd = QPushButton(self)                          # the assistant, on every page, bottom corner
        self.b_nabd.clicked.connect(lambda: self.toggle_chat())
        self._place_nabd()
        for key, fn in (("F5", self._start), ("F6", self._pause), ("F8", lambda: self._stop()), ("F7", self._demo_start), ("Esc", lambda: self.btn_estop.setChecked(not self.btn_estop.isChecked())),
                        ("F11", self._toggle_present), ("Ctrl+P", lambda: self._export_pdf())):
            QShortcut(QKeySequence(key), self, activated=fn)

    # ------------------------------------------------------------------ assistant "Nabd"
    def _place_nabd(self) -> None:
        if not hasattr(self, "b_nabd"):
            return
        self.b_nabd.setText("  " + T("as_btn"))
        self.b_nabd.setIcon(icon("pulse", "#0f766e"))
        self.b_nabd.setIconSize(QSize(30, 30))
        self.b_nabd.setStyleSheet("QPushButton{background:#0d9488; color:white; border:2px solid white; border-radius:24px; padding:0 18px 0 10px; font-size:15px; font-weight:700;} QPushButton:hover{background:#7c3aed;}")
        self.b_nabd.setFixedHeight(48)
        self.b_nabd.adjustSize()
        x = 16 if SET["lang"] == "ar" else self.width() - self.b_nabd.width() - 16
        self.b_nabd.move(x, self.height() - self.b_nabd.height() - 34)
        self.b_nabd.raise_()
        if self.chat is not None:
            w, h = min(470, self.width() - 32), min(580, self.height() - 110)
            self.chat.setGeometry(16 if SET["lang"] == "ar" else self.width() - w - 16, self.height() - h - 86, w, h)
            self.chat.raise_()

    def resizeEvent(self, ev) -> None:  # noqa: N802
        super().resizeEvent(ev)
        self._place_nabd()

    def toggle_chat(self) -> None:
        if self.chat is None:
            self.chat = ChatBox(self)
            self.chat.greet()
            self._place_nabd()
            self.chat.show()
        else:
            self.chat.setVisible(not self.chat.isVisible())
        self.b_nabd.raise_()

    def command(self, intent: str, n: int | None = None) -> tuple:
        """Carry out what the assistant understood. Returns (answer, buttons)."""
        lang = SET["lang"]
        ar = lang == "ar"
        if intent in BOARDS:
            self._go_gui(self.case)
            self.set_board_type(intent)
            self.tabs.setCurrentIndex(2)
            name = L(BOARDS[intent])
            text = T("as_board_ok" if self.link_ready else "as_board_wait", b=name)
            if intent not in CASE_BOARDS:
                text += "\n" + T("as_no_motor")
            return text, ("start", "faster", "stronger") if self.link_ready else ("not_found", "no_board")
        if intent in ("faster", "slower", "speed"):
            self.set_hand(speed=n if intent == "speed" else HAND["speed"] + (15 if intent == "faster" else -15))
        elif intent in ("stronger", "weaker", "force"):
            self.set_hand(force=n if intent == "force" else HAND["force"] + (15 if intent == "stronger" else -15))
        if intent in ("speed", "force"):
            key = "faster" if intent == "speed" else "stronger"
            return assistant.answer(key, lang, speed=int(HAND["speed"]), force=int(HAND["force"])), ("faster", "slower", "stronger")
        _, en, arab, buttons = assistant.INTENTS[intent]
        text = assistant.answer(intent, lang, speed=int(HAND["speed"]), force=int(HAND["force"]))
        if intent in ("case1", "case2"):
            self._go_gui(int(intent[-1]))
            if self.link_ready:
                text = (arab if ar else en).split(".")[0] + ". " + T("as_board_ok", b=L(self.board_name()))
                buttons = ("start", "faster", "stronger")
        elif intent == "no_board":
            self._go_gui(self.case)
            self.cmb_src.setCurrentIndex(1 if self._control() == "EMG" else 0)
        elif intent in ("start", "demo"):
            self._go_gui(self.case)
            self.tabs.setCurrentIndex(0)
            (self._demo_start if intent == "demo" else self._start)()
        elif intent == "stop":
            self._stop()
        elif intent in ("pause", "resume"):
            if self.paused == (intent == "resume"):
                self._pause()
        elif intent == "reset":
            self._reset_click()
        elif intent == "estop":
            self.btn_estop.setChecked(True)
        elif intent in ("pdf", "export_all"):
            if len(self.full["t"]) < 3:
                return T("as_nothing"), ("start", "demo")
            QTimer.singleShot(300, (lambda: self._export_pdf()) if intent == "pdf" else (lambda: self._export_all()))
        elif intent == "folder":
            QTimer.singleShot(300, self._open_folder)
        elif intent == "tune":
            self._go_gui(self.case)
            if self._control() == "EEG":
                self.cmb_ctl.setCurrentIndex(SOURCES.index("EMG"))
            QTimer.singleShot(300, self.start_tune)
        elif intent == "defaults":
            self.set_hand(**HAND_DEFAULT)
        elif intent.startswith("sig_"):
            self._go_gui(self.case)
            self.cmb_ctl.setCurrentIndex(SOURCES.index({"sig_eeg": "EEG", "sig_emg": "EMG", "sig_both": "EEG+EMG"}[intent]))
        elif intent == "present":
            self._go_gui(self.case)
            QTimer.singleShot(300, self._toggle_present)
        elif intent in ("boards", "results"):
            self._go_gui(self.case)
            self.tabs.setCurrentIndex(2 if intent == "boards" else 4)
        elif intent in ("arabic", "english"):
            self._on_setting("lang", "ar" if intent == "arabic" else "en")
        return text, buttons

    # ------------------------------------------------------------------ settings of the hand
    def set_hand(self, **values) -> None:
        for k, v in values.items():
            HAND[k] = min(max(float(v), HAND_RANGE[k][0]), HAND_RANGE[k][1])
        save_settings()
        self.eng.apply_hand()
        self._show_hand()
        self._send_hand()

    def _send_hand(self) -> None:
        """A board with its own motor control gets the same settings."""
        if self.link is None or not self.link_ready or not self.link.identity.get("case"):
            return
        self.link.send(f"set speed {HAND['speed']:.0f}")
        self.link.send(f"set force {HAND['force']:.0f}")
        self.link.send(f"set emg {HAND['on']:.0f} {min(HAND['off'], 0.85 * HAND['on']):.0f} {HAND['hold']:.0f}")
        if HAND["max_mv"] > HAND["rest_mv"] + 60:
            self.link.send(f"set cal {HAND['rest_mv']:.0f} {HAND['max_mv']:.0f}")

    HAND_ROWS = (("speed", "h_speed", "%"), ("force", "h_force", "%"), ("on", "h_on", "%"), ("hold", "h_hold", "ms"), ("focus", "h_focus", "%"))

    def _hand_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        self.hand_sl, self.hand_lbl = {}, {}
        for key, name, unit in self.HAND_ROWS:
            lab = self.hand_lbl[key] = QLabel()
            sl = self.hand_sl[key] = QSlider(Qt.Horizontal)
            sl.setRange(*HAND_RANGE[key])
            sl.setMinimumHeight(24)
            sl.valueChanged.connect(lambda x, k=key: self.set_hand(**({"on": x, "off": round(0.6 * x)} if k == "on" else {k: x})))
            v.addWidget(lab)
            v.addWidget(sl)
        h = QHBoxLayout()
        self.b_ai = QPushButton(T("h_ai"))
        self.b_ai.setStyleSheet("QPushButton{background:#7c3aed; color:white; font-weight:700; padding:8px 14px;}")
        self.b_ai.clicked.connect(lambda: self.start_tune())
        b = QPushButton(T("h_default"))
        b.clicked.connect(lambda: self.set_hand(**HAND_DEFAULT))
        h.addWidget(self.b_ai, 2)
        h.addWidget(b, 1)
        v.addLayout(h)
        self.lbl_tune = QLabel(T("h_note"))
        self.lbl_tune.setWordWrap(True)
        v.addWidget(self.lbl_tune)
        v.addStretch(1)
        self._show_hand()
        return w

    def _show_hand(self) -> None:
        if not hasattr(self, "hand_sl"):
            return
        for key, name, unit in self.HAND_ROWS:
            sl = self.hand_sl[key]
            sl.blockSignals(True)
            sl.setValue(int(round(HAND[key])))
            sl.blockSignals(False)
            self.hand_lbl[key].setText(f"<b>{T(name)}</b>: \u200e{HAND[key]:.0f} {unit}\u200e")
        self.sl_lim.blockSignals(True)
        self.sl_lim.setValue(int(round(HAND["force"])))
        self.sl_lim.blockSignals(False)
        lim = self.eng.params.N_limit
        self.lbl_lim.setText(f"{T('flimit')}: \u200e{lim:.1f} N\u200e")
        self.hf.set_ydata([lim, lim])
        self.tf.set_y(lim)
        if hasattr(self, "axU"):
            self.lon.set_ydata([HAND["on"] / 100] * 2)
            self.loff.set_ydata([min(HAND["off"], 0.85 * HAND["on"]) / 100] * 2)

    # ---- the AI chooses the settings: 5 s of rest, 5 s of contraction
    TUNE_S = 5.0

    # ------------------------------------------------------------------ live test on the own body
    def _body_dialog(self) -> None:
        d = bodymode.BodyDialog(self, SET["lang"] if SET["lang"] in ("en", "ar") else "en", self.case, "EEG" if self.stack.currentWidget() is self.gui_page and self._control() == "EEG" and self.body else "EMG")
        if d.exec_() == QDialog.Accepted:
            self.start_body(d.case(), d.signal())

    def start_body(self, case: int, signal: str) -> None:
        self.stop_body()
        self._hold_board(False)
        self._reset()
        self.body = bodymode.BodyMode(self, case, signal, SET["lang"] if SET["lang"] in ("en", "ar") else "en", SOURCES, lambda kind: kind in FIRMWARE_OF)

    def stop_body(self) -> None:
        if self.body is not None:
            mode, self.body = self.body, None
            mode.close()

    def start_tune(self) -> None:
        if self._control() == "EEG":
            self.lbl_tune.setText(T("t_none"))
            return
        real = self.cmb_src.currentIndex() == 2 and self.board_signal() in ("EMG", "BOTH") and not self.link.identity.get("test", True)
        if not (self.running or self.paused):
            if self.cmb_src.currentIndex() != 2:
                self.cmb_src.setCurrentIndex(1)
            self._start()
        self.tune = {"t": 0.0, "rest": [], "hold": [], "real": real, "sensor": EmgSensor(int(time.time()) % 10000)}
        self.tabs.setCurrentIndex(2)
        self.side.setCurrentIndex(0)

    def _tune_step(self) -> None:
        t = self.tune
        if t is None:
            return
        t["t"] += TICK_MS / 1000.0
        part = "rest" if t["t"] <= self.TUNE_S else "hold"
        if t["real"]:
            if self.emg_in:
                t[part] += [mv for _, mv, _ in self.emg_in]
        else:                                                    # no sensor: the simulated person follows the text on the screen
            for _ in range(2):
                t[part].append(1000 * t["sensor"].sample(0.0 if part == "rest" else 0.9))
            self.sl_emg.setValue(0 if part == "rest" else 90)
        if t["t"] < 2 * self.TUNE_S:
            self.lbl_tune.setText(T("t_rest" if part == "rest" else "t_hold", s=int(self.TUNE_S * (1 if part == "rest" else 2) - t["t"]) + 1))
            return
        self.tune = None
        self.sl_emg.setValue(0)
        try:
            got = self.ai.settings(t["rest"], t["hold"])
        except ValueError:
            self.tune_ok = False
            self.lbl_tune.setText(T("t_fail"))
            return
        self.tune_ok = True
        if not t["real"]:
            got.pop("rest_mv"), got.pop("max_mv")
        self.set_hand(**got)
        text = T("t_ok", on=got["on"], off=got["off"], hold=got["hold"])
        self.lbl_tune.setText(text)
        self._console_add(f"AI settings: close {got['on']} %, open {got['off']} %, {got['hold']} ms")
        if self.chat is not None and self.chat.isVisible():
            self.chat.say(text, ("start", "faster", "stronger"))

    # ------------------------------------------------------------------ pages / settings
    def _make_welcome(self) -> None:
        old = self.welcome
        self.welcome = WelcomePage(self._go_gui, self._go_demo, self._on_setting, last_sessions(), self._body_dialog)
        self.stack.addWidget(self.welcome)
        self._show_board()
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()

    def _go_gui(self, case: int = 1) -> None:
        self._set_case(case)
        self.stack.setCurrentWidget(self.gui_page)

    def _go_demo(self, case: int = 1) -> None:
        self._go_gui(case)
        self._demo_start()

    def _make_present(self) -> None:
        old = self.present
        self.present = PresentPage(self)
        self.stack.addWidget(self.present)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()

    def _toggle_present(self) -> None:
        """Presentation mode: full screen, large text, only the hand, the state, two gauges and two plots."""
        if self.stack.currentWidget() is self.present:
            self.stack.setCurrentWidget(self.gui_page)
            self.statusBar().show()
            self.showMaximized() if self._was_max else self.showNormal()
        else:
            self._was_max = self.isMaximized()
            self.present.setup()
            self.stack.setCurrentWidget(self.present)
            self.statusBar().hide()
            self.showFullScreen()

    def _set_estop(self, on: bool) -> None:
        """One emergency stop, two buttons (top of the GUI and presentation page). A connected board stops too."""
        self.eng.sim.sup.estop = on
        if self.link is not None and not self._estop_board and not (self._board_stopped and not on):
            self.link.send("estop" if on else "run")
            self._estop_t = time.monotonic()
        if on and self.stopped:
            self._opening = 10.0
        elif on and self.eng.t > 0 and not self.running:         # also a paused hand must open
            self.running, self.paused = True, False
        for b in (self.btn_estop, self.present.btn_estop if self.present is not None else None):
            if b is not None:
                b.blockSignals(True)
                b.setChecked(on)
                b.setText(T("estop_on") if on else T("estop_btn"))
                b.blockSignals(False)

    def _set_case(self, case: int) -> None:
        if case not in CASES:
            case = 1
        if case != self.case or self.eng.case != case:
            self._reset()
            self.case = case
            self.eng = Engine(case, self._control())
            self.eng.sim.sup.estop = self.btn_estop.isChecked()
            self.eng.sim.effort = self.sl_emg.value() / 100.0
            self.eng.set_fault(self._fault)
            self.eng.sim.plant.object_present = self.chk_obj.isChecked()
        self.cmb_case.blockSignals(True)
        self.cmb_case.setCurrentIndex(0 if case == 1 else 1)
        self.cmb_case.blockSignals(False)
        self._apply_case_widgets()

    def _apply_case_widgets(self) -> None:
        lang = SET["lang"] if SET["lang"] in ("en", "ar") else "en"
        self.setWindowTitle(project_title() + " - " + CASE_NAMES[self.case][lang])
        self.lF.set_color(TH()[f"c{self.case}"])
        self.lQ.set_color(TH()[f"c{self.case}"])
        self._limit_default = CASES[self.case]["params"]().N_limit
        self._on_limit(self.sl_lim.value())
        self._setup_actuators()
        self._pid_default = (self.eng.params.kp, self.eng.params.ki, self.eng.params.kd)
        self._show_gains()
        self.cad_frames = self._load_cad_frames()
        self.view.set_case(self.case)
        if self.present is not None:
            self.present.setup()
        self.canvas.draw_idle()

    def _open_settings(self) -> None:
        d = SettingsDialog(self)
        if d.exec_() == QDialog.Accepted:
            SET.update(d.values())
            save_settings()
            QTimer.singleShot(0, self._apply_settings)

    def _go_home(self) -> None:
        self.stop_body()
        self._hold_board(True)
        self._reset()                                            # the run goes to the page "Runs" and to "Last session"
        self._make_welcome()
        self.stack.setCurrentWidget(self.welcome)

    def _on_setting(self, key: str, val) -> None:
        if SET[key] == val:
            return
        SET[key] = val
        save_settings()
        QTimer.singleShot(0, self._apply_settings)      # deferred: the combo that fired may be inside a page we rebuild

    def _apply_settings(self) -> None:
        apply_theme(QApplication.instance())
        on_gui = self.stack.currentWidget() is self.gui_page
        src = self.cmb_src.currentIndex() if self.gui_page is not None else 0
        ctl = self.cmb_ctl.currentIndex() if self.gui_page is not None else 0
        old = self.gui_page
        if old is not None:
            self.stop_body()
            self._reset()
        self._build()
        self._set_case(self.case)
        self.stack.addWidget(self.gui_page)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()
        self._refresh_recordings()
        self.cmb_src.setCurrentIndex(src)
        self.cmb_ctl.setCurrentIndex(ctl)
        self._on_control()
        self._make_present()
        self._place_nabd()
        self._set_estop(self.eng.sim.sup.estop)
        self._make_welcome()
        self.stack.setCurrentWidget(self.gui_page if on_gui else self.welcome)

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        self._needs = ""
        th = TH()
        root = QWidget()
        self.gui_page = root
        v = QVBoxLayout(root)
        v.setContentsMargins(10, 6, 10, 4)
        v.setSpacing(4)
        bar = QFrame()                                           # one low row: logos, title | device | home, settings, presentation | E-STOP
        bar.setObjectName("bar")
        bar.setStyleSheet(f"#bar{{background:{th['panel']}; border:1px solid {th['grid']}; border-radius:12px;}}")
        top = QHBoxLayout(bar)
        top.setContentsMargins(12, 6, 6, 6)
        top.setSpacing(8)
        for stem, w_ in (("university_logo", 52), ("faculty_logo", 42), ("department_logo", 42)):
            top.addWidget(logo_label(stem, 40, w_))
        title = QLabel(project_title().replace("Controlled ", "Controlled\n").replace(" بالتحكم", "\nبالتحكم"))
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title.setStyleSheet(f"color:{th['fg']}; padding:0 6px;")
        title.setWordWrap(True)
        title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        top.addWidget(title, 1)

        def line() -> QFrame:
            f_ = QFrame()
            f_.setFixedSize(1, 30)
            f_.setStyleSheet(f"background:{th['grid']};")
            return f_

        flat = f"background:{th['bg']}; color:{th['fg']}; border:1px solid {th['grid']}; border-radius:8px; font-size:13px; font-weight:600;"
        self.cmb_case = QComboBox()
        for c in sorted(CASES):
            self.cmb_case.addItem(icon(CASE_ICON[c]), CASE_NAMES[c][SET["lang"] if SET["lang"] in ("en", "ar") else "en"].split(" (")[0])
        self.cmb_case.setIconSize(QSize(26, 26))
        self.cmb_case.currentIndexChanged.connect(lambda i: self._set_case(i + 1))
        self.cmb_case.setMinimumWidth(180)
        self.cmb_case.setToolTip(T("device"))
        self.cmb_case.setStyleSheet(f"QComboBox{{{flat} padding:2px 12px;}} QComboBox:hover{{border-color:#0d9488;}} QComboBox::drop-down{{border:none; width:24px;}}")
        lab = QLabel(T("device"))
        lab.setStyleSheet(f"color:{th['muted']}; font-weight:600;")
        top.addWidget(line())
        top.addWidget(lab)
        top.addWidget(self.cmb_case)
        top.addWidget(line())
        for sign, key, tip, fn in (("home", "home", "back", self._go_home), ("gear", "settings", "settings", self._open_settings), ("expand", "present", "present_tip", self._toggle_present)):
            b_ = QPushButton(T(key))
            b_.setIcon(icon(sign))
            b_.setIconSize(QSize(24, 24))
            b_.setToolTip(T(tip))
            b_.setStyleSheet(f"QPushButton{{{flat} padding:2px 12px;}} QPushButton:hover{{background:#0d9488; color:white; border-color:#0d9488;}}")
            b_.clicked.connect(lambda _=False, f=fn: f())
            b_.setFixedHeight(42)
            top.addWidget(b_)
        self.pill = QPushButton()                                # Connected (green) or Disconnected (red)
        self.pill.setFixedHeight(42)
        self.pill.setMinimumWidth(170)
        self.pill.clicked.connect(lambda: self.tabs.setCurrentIndex(2))
        top.addWidget(line())
        top.addWidget(self.pill)
        self._pill_state = None
        self.btn_estop = estop_button(17)
        self.btn_estop.setFixedWidth(215)
        self.btn_estop.toggled.connect(self._set_estop)
        top.addWidget(line())
        for w_ in (self.cmb_case, self.btn_estop):
            w_.setFixedHeight(42)
        top.addWidget(self.btn_estop)
        v.addWidget(bar)

        body = QHBoxLayout()

        # ---- left: controls
        left = QVBoxLayout()
        left.setSpacing(8)
        left_w = QWidget()
        left_w.setLayout(left)
        left_w.setFixedWidth(318)
        left_sa = QScrollArea()
        left_sa.setWidget(left_w)
        left_sa.setWidgetResizable(True)
        left_sa.setFrameShape(QFrame.NoFrame)
        left_sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        left_sa.setFixedWidth(340)
        body.addWidget(left_sa, 0)
        g0 = QGroupBox(T("control"))
        l0 = QVBoxLayout(g0)
        self.cmb_ctl = QComboBox()
        self.cmb_ctl.addItems([T("ctl_" + c) for c in SOURCES])
        self.cmb_ctl.currentIndexChanged.connect(self._on_control)
        l0.addWidget(self.cmb_ctl)
        self.lbl_emg = QLabel(T("effort") + ": 0 %")
        self.lbl_emg.setWordWrap(True)
        l0.addWidget(self.lbl_emg)
        self.sl_emg = QSlider(Qt.Horizontal)
        self.sl_emg.setRange(0, 100)
        self.sl_emg.setMinimumHeight(26)
        self.sl_emg.valueChanged.connect(self._on_effort)
        l0.addWidget(self.sl_emg)
        self.chk_emg = QCheckBox(T("emg_lost"))
        self.chk_emg.toggled.connect(lambda on: setattr(self.eng.sim, "emg_lost", on))
        l0.addWidget(self.chk_emg)
        left.addWidget(g0)
        g1 = QGroupBox(T("data_source"))
        l1 = QVBoxLayout(g1)
        self.cmb_src = QComboBox()
        self.cmb_src.addItems([T("src0"), T("src1"), T("src2")])
        self.cmb_src.currentIndexChanged.connect(self._on_source)
        self.cmb_src.activated.connect(lambda i: self.tabs.setCurrentIndex(2) if i == 2 and not self.link_ready else None)
        l1.addWidget(self.cmb_src)
        self.cmb_rec = QComboBox()
        l1.addWidget(self.cmb_rec)
        b_browse = QPushButton(T("browse"))
        b_browse.clicked.connect(self._browse)
        l1.addWidget(b_browse)
        h = QHBoxLayout()
        l_speed = QLabel(T("speed"))
        h.addWidget(l_speed)
        self.cmb_speed = QComboBox()
        self.cmb_speed.addItems(["1x", "2x", "5x", "10x"])
        self.cmb_speed.setCurrentIndex(SET["speed"])
        h.addWidget(self.cmb_speed)
        l1.addLayout(h)
        self.cmb_board = QComboBox()                             # type of the board, "find by itself" is the first entry
        self.cmb_board.addItem(T("b_type") + ": " + T("b_auto"), "auto")
        for key, name in BOARDS.items():
            self.cmb_board.addItem(L(name), key)
        self.cmb_board.setCurrentIndex(max(0, self.cmb_board.findData(self.board_kind)))
        self.cmb_board.currentIndexChanged.connect(lambda i: self.set_board_type(self.cmb_board.itemData(i)))
        self.cmb_port = QComboBox()
        self.cmb_port.activated.connect(lambda i: self.connect_board(self.cmb_port.itemData(i)))
        self.lbl_link = QLabel()
        self.lbl_link.setWordWrap(True)
        self.b_install = QPushButton(T("b_install"))
        self.b_install.clicked.connect(lambda: self._board_dialog())
        self.w_serial = [self.cmb_board, self.cmb_port, self.lbl_link, self.b_install]
        for w_ in self.w_serial:
            l1.addWidget(w_)
        self.w_rec = [self.cmb_rec, b_browse, self.cmb_speed, l_speed]
        left.addWidget(g1)

        g2 = QGroupBox(T("run"))
        l2 = QGridLayout(g2)
        self.btn_start = QPushButton(T("start"))
        self.btn_start.setStyleSheet("background:#0d9488; color:white; font-weight:700; padding:8px;")
        self.btn_start.clicked.connect(self._start)
        self.btn_pause = QPushButton(T("pause"))
        self.btn_pause.clicked.connect(self._pause)
        self.btn_reset = QPushButton(T("reset"))
        self.btn_reset.clicked.connect(self._reset_click)
        self.btn_stop = QPushButton("\u25A0  " + T("stop"))     # ends the run; the E-STOP at the top is for an emergency
        self.btn_stop.setToolTip(T("stop_tip"))
        self.btn_stop.setStyleSheet("QPushButton{background:#334155; color:white; font-weight:700; padding:8px;} QPushButton:disabled{background:#cbd5e1; color:#64748b;}")
        self.btn_stop.clicked.connect(lambda: self._stop())
        l2.addWidget(self.btn_start, 0, 0)
        l2.addWidget(self.btn_pause, 0, 1)
        l2.addWidget(self.btn_reset, 1, 0)
        l2.addWidget(self.btn_stop, 1, 1)
        self.btn_demo = QPushButton(T("demo"))
        self.btn_demo.setStyleSheet("background:#7c3aed; color:white; font-weight:700; padding:6px;")
        self.btn_demo.clicked.connect(self._demo_start)
        l2.addWidget(self.btn_demo, 2, 0, 1, 2)
        self.btn_body = QPushButton(bodymode.TEXT[SET["lang"] if SET["lang"] in ("en", "ar") else "en"]["button"])
        self.btn_body.setStyleSheet("background:#1d4ed8; color:white; font-weight:700; padding:6px;")
        self.btn_body.setMinimumHeight(28)
        self.btn_body.clicked.connect(lambda _=False: self._body_dialog())
        l2.addWidget(self.btn_body, 3, 0, 1, 2)
        g2e = QGroupBox(T("export_grp"))
        l2e = QGridLayout(g2e)
        self.b_exp = {}
        for i, (kind, fn) in enumerate((("pdf", self._export_pdf), ("xlsx", self._export_xlsx), ("csv", self._export_csv), ("png", self._export_image))):
            b = self.b_exp[kind] = QPushButton(T("export_" + kind))
            b.clicked.connect(lambda _=False, f=fn: f())
            l2e.addWidget(b, i // 2, i % 2)
        b = self.b_exp["all"] = QPushButton(T("export_all"))
        b.clicked.connect(lambda: self._export_all())
        l2e.addWidget(b, 2, 0, 1, 2)
        b = self.b_exp["folder"] = QPushButton(T("open_folder"))
        b.clicked.connect(lambda: self._open_folder())
        l2e.addWidget(b, 3, 0, 1, 2)
        for b_ in (self.btn_start, self.btn_pause, self.btn_reset, self.btn_stop, self.btn_demo, *self.b_exp.values()):
            b_.setMinimumHeight(28)
        left.addWidget(g2)

        self.g_manual = QGroupBox(T("manual"))
        l3 = QVBoxLayout(self.g_manual)
        for name, st, col in ((T("b_relaxed"), 0, "#16a34a"), (T("b_focused"), 1, "#0d9488"), (T("b_sleepy"), 2, "#f59e0b")):
            b = QPushButton(name)
            b.setStyleSheet(f"background:{col}; color:white; font-weight:700; padding:6px;")
            b.clicked.connect(lambda _=False, s=st: self._manual(s))
            l3.addWidget(b)
        b = QPushButton(T("b_lost"))
        b.setStyleSheet("background:#6b7280; color:white; padding:6px;")
        b.clicked.connect(lambda: self._manual(None, True))
        l3.addWidget(b)
        left.addWidget(self.g_manual)

        g6 = QGroupBox(T("cond"))
        l6 = QVBoxLayout(g6)
        self.cmb_fault = QComboBox()
        self.cmb_fault.addItems([T(f) for f in FAULTS])
        self.cmb_fault.setCurrentIndex(FAULTS.index(self._fault))
        self.cmb_fault.currentIndexChanged.connect(self._on_fault)
        l6.addWidget(self.cmb_fault)
        self.chk_obj = QCheckBox(T("object"))
        self.chk_obj.setChecked(True)
        self.chk_obj.toggled.connect(self._on_object)
        l6.addWidget(self.chk_obj)
        self.chk_drive = QCheckBox(T("drive"))
        self.chk_drive.setChecked(True)
        self.chk_drive.setToolTip(L("Untick to watch the EEG decisions without moving the device"))
        self.chk_drive.toggled.connect(lambda on: setattr(self.eng, "drive", on))
        l6.addWidget(self.chk_drive)
        self.lbl_lim = QLabel()
        l6.addWidget(self.lbl_lim)
        self.sl_lim = QSlider(Qt.Horizontal)
        self.sl_lim.setRange(30, 100)
        self.sl_lim.setValue(int(HAND["force"]))
        self.sl_lim.setMinimumHeight(24)
        self.sl_lim.valueChanged.connect(self._on_limit)
        l6.addWidget(self.sl_lim)
        left.addWidget(g6)
        left.addWidget(g2e)
        g5 = QGroupBox(T("pid_live"))
        l5 = QGridLayout(g5)
        l5.setVerticalSpacing(4)
        self.pid_lbl = {}; self.pid_sl = {}
        self._pid_default = (self.eng.params.kp, self.eng.params.ki, self.eng.params.kd)
        for r_, (nm, hi) in enumerate((("Kp", 20.0), ("Ki", 10.0), ("Kd", 0.5))):
            lab = QLabel(nm)
            lab.setMinimumWidth(110)
            sl = QSlider(Qt.Horizontal)
            sl.setRange(0, 1000)
            sl.setMinimumHeight(24)
            sl.valueChanged.connect(lambda v, n=nm.lower(), h=hi, lb=lab, nm_=nm: self._set_gain(n, v / 1000.0 * h, lb, nm_))
            l5.addWidget(lab, 2 * r_, 0)
            l5.addWidget(sl, 2 * r_ + 1, 0)
            self.pid_lbl[nm] = lab; self.pid_sl[nm] = (sl, hi)
        b_pid = QPushButton(L("Reset gains to default"))
        b_pid.clicked.connect(self._reset_gains)
        l5.addWidget(b_pid, 6, 0)
        left.addWidget(g5)

        left.addStretch(1)
        for w_ in left_w.findChildren((QPushButton, QComboBox, QLineEdit)):
            w_.setMinimumHeight(32)
            if isinstance(w_, QPushButton) and "{" not in w_.styleSheet():
                w_.setStyleSheet((w_.styleSheet() or "") + " padding:4px 8px;")
        for gb_ in left_w.findChildren(QGroupBox):
            gb_.setStyleSheet("QGroupBox{margin-top:16px; padding-top:8px; font-weight:700;} QGroupBox::title{subcontrol-origin:margin; left:8px;}")

        # ---- centre: badge + CAD view + plots
        mid = QVBoxLayout()
        body.addLayout(mid, 1)
        self.badge = Badge()
        mid.addWidget(self.badge)
        row = QHBoxLayout()
        self.view = HandView()                                   # 3D hand
        self.view.setMinimumSize(250, 300)
        self.cad_frames = self._load_cad_frames()                # pictures of the PDF report
        row.addWidget(self.view, 6)
        self.fig = Figure(figsize=(6, 6), tight_layout=True)
        self.axE, self.axU, self.axQ, self.axF = self.fig.subplots(4, 1)
        self.axE.set_ylabel(L("EEG [V]"))
        self.axU.set_ylabel(L("EMG command"))
        self.axQ.set_ylabel(L("closure [%]"))
        self.axF.set_ylabel(L("grip force [N]"))
        (self.lS,) = self.axE.plot([], [], color="#0d9488", lw=2, drawstyle="steps-post")         # state set by hand (no EEG signal)
        (self.lE,) = self.axE.plot([], [], lw=.7, color="#111827")
        (self.lU,) = self.axU.plot([], [], color="#d97706", lw=1.2)
        self.lon = self.axU.axhline(HAND["on"] / 100, color="#16a34a", ls=":", lw=.9)
        self.loff = self.axU.axhline(min(HAND["off"], 0.85 * HAND["on"]) / 100, color="#dc2626", ls=":", lw=.9)
        self.axU.set_ylim(-0.05, 1.25)
        (self.lT,) = self.axQ.plot([], [], "--", lw=.9, color="#94a3b8", label=L("reference"))
        (self.lQ,) = self.axQ.plot([], [], color="#0d9488", label=L("closure"))
        self.hq = self.axQ.axhline(100.0, color="gray", ls=":", lw=.8)
        note = dict(fontsize=7, ha="right", va="bottom", color=th["muted"])
        self.axQ.text(0.995, 101, L("100 % = object touched"), transform=self.axQ.get_yaxis_transform(), **note)
        (self.lF,) = self.axF.plot([], [], color="#0d9488")
        self.hf = self.axF.axhline(7.0, color="#dc2626", ls=":", lw=.8)
        self.tf = self.axF.text(0.995, 7.0, L("force limit = 100 % pressure"), transform=self.axF.get_yaxis_transform(), **note)
        for a in (self.axE, self.axU, self.axQ, self.axF):
            a.grid(alpha=.3)
        self.fig.patch.set_facecolor(th["plot_bg"])
        for a in (self.axE, self.axU, self.axQ, self.axF):
            a.set_facecolor(th["plot_bg"])
            a.tick_params(colors=th["fg"])
            a.xaxis.label.set_color(th["fg"])
            a.yaxis.label.set_color(th["fg"])
            a.title.set_color(th["fg"])
            for sp in a.spines.values():
                sp.set_color(th["grid"])
        self.lE.set_color(th["eeg"])
        self.axQ.legend(fontsize=7, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, borderaxespad=0.1, facecolor=th["plot_bg"], labelcolor=th["fg"], framealpha=0.6)
        self.canvas = FigureCanvas(self.fig)
        self.canvas.setMinimumWidth(290)
        row.addWidget(self.canvas, 6)
        mid.addLayout(row, 1)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(90)
        self.console.setPlaceholderText(T("console"))
        self._prev = (None, None, None)
        self._need_case_widgets = True

        # ---- right: values
        right = QVBoxLayout()
        right_w = QWidget(); right_w.setLayout(right); right_w.setFixedWidth(350)
        body.addWidget(right_w, 0)
        gg = QGroupBox()
        gg.setStyleSheet("QGroupBox{margin-top:4px; padding-top:2px;}")
        lg = QVBoxLayout(gg)
        self.bar_q, self.bar_p = Gauge(), Gauge()                # closure up to the touch, then pressure
        self.lbl_q = QLabel("-")
        self.lbl_q.setAlignment(Qt.AlignCenter)
        for w_ in (self.bar_q, self.bar_p, self.lbl_q):
            lg.addWidget(w_)
        right.addWidget(gg)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels([T("value"), T("now")])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(27)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setFixedWidth(330)
        self.table.setColumnWidth(1, 150)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self.rows = ["source", "control signal", "sampling rate fs [Hz]", "window quality", "probability Relaxed", "probability Focused",
                     "probability Sleepy", "confidence", "supervisor mode", "EMG command [0-1]", "reference closure [%]", "closure [%]",
                     "pressure [% of limit]", "grip force [N]", "actuator force [N]", "sim time [s]"] + ([f"feat: {n}" for n in FEATURE_NAMES] if SET["feats"] else [])
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            self.table.setItem(i, 0, QTableWidgetItem(T("row:" + r) if ("row:" + r) in TXT[SET["lang"]] else r))
            self.table.setItem(i, 1, QTableWidgetItem("-"))
        right.addWidget(self.table, 0)
        right.addWidget(self.console, 1)
        self.setStatusBar(QStatusBar())
        self.chip = QPushButton()                                # state of the board, opens the page Boards
        self.chip.setFocusPolicy(Qt.NoFocus)
        self.chip.clicked.connect(lambda: self.tabs.setCurrentIndex(2))
        self.statusBar().addPermanentWidget(self.chip)
        self.statusBar().addPermanentWidget(QLabel(T("keys")))
        bw = QWidget()
        bw.setLayout(body)
        tabs = self.tabs = QTabWidget()
        tabs.addTab(bw, T("tab_live"))
        tabs.addTab(self._actuators_tab(), T("tab_act"))
        tabs.addTab(self._board_tab(), T("tab_board"))
        tabs.addTab(self._runs_tab(), T("tab_runs"))
        tabs.addTab(self._results_tab(), T("tab_results"))
        ab = QLabel(about_html())
        ab.setWordWrap(True)
        ab.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        ab.setMargin(20)
        tabs.addTab(ab, T("tab_about"))
        v.addWidget(tabs, 1)
        self._show_hand()

    # ------------------------------------------------------------------ test conditions
    def _on_fault(self, i: int) -> None:
        self._fault = FAULTS[max(0, i)]
        self.eng.set_fault(self._fault)
        self._console_add("fault: " + TXT["en"][self._fault])

    def _on_object(self, on: bool) -> None:
        self.eng.sim.plant.object_present = on
        self._console_add("object placed in the hand" if on else "object removed")

    def _on_limit(self, percent: int) -> None:
        if percent != HAND["force"]:
            self.set_hand(force=percent)
        lim = self.eng.params.N_limit = self._limit_default * percent / 100.0
        self.lbl_lim.setText(f"{T('flimit')}: \u200e{lim:.1f} N\u200e")
        self.hf.set_ydata([lim, lim])
        self.tf.set_y(lim)

    # ------------------------------------------------------------------ page "Actuators"
    def _style_axes(self, fig, axes) -> None:
        th = TH()
        fig.patch.set_facecolor(th["plot_bg"])
        for a in axes:
            a.set_facecolor(th["plot_bg"])
            a.grid(alpha=.3)
            a.tick_params(colors=th["fg"])
            for lb in (a.xaxis.label, a.yaxis.label, a.title):
                lb.set_color(th["fg"])
            for sp in a.spines.values():
                sp.set_color(th["grid"])

    def _actuators_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        self.tab_act = QTableWidget(0, 7)
        self.tab_act.setHorizontalHeaderLabels([L(q) for q in ("Actuator", "Travel [mm]", "Goal [mm]", "Closure [%]", "Fingertip [N]", "Actuator [N]", "Voltage [V]")])
        self.tab_act.verticalHeader().setVisible(False)
        self.tab_act.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tab_act.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_act.verticalHeader().setDefaultSectionSize(38)
        self.fig2 = Figure(figsize=(6, 6), tight_layout=True)
        self.ax2 = list(self.fig2.subplots(3, 1))
        self.canvas2 = FigureCanvas(self.fig2)
        lay.addWidget(self.tab_act, 5)
        lay.addWidget(self.canvas2, 6)
        return w

    def _setup_actuators(self) -> None:
        names = self.eng.params.actuators
        self.tab_act.setRowCount(len(names))
        for i, n in enumerate(names):
            for k in range(7):
                it = QTableWidgetItem(L(n) if k == 0 else "-")
                it.setTextAlignment(Qt.AlignCenter if k else Qt.AlignVCenter | Qt.AlignLeft)
                self.tab_act.setItem(i, k, it)
            self.tab_act.item(i, 0).setForeground(QColor(ACT_COLORS[i]))
        for a, yl in zip(self.ax2, ("travel [mm]", "fingertip force [N]", "voltage [V]")):
            a.clear()
            a.set_ylabel(L(yl))
        self.ax2[2].set_xlabel(L("time [s]"))
        self.ln2 = [[a.plot([], [], color=ACT_COLORS[i], lw=1.2, label=L(n))[0] for i, n in enumerate(names)] for a in self.ax2]
        self._style_axes(self.fig2, self.ax2)
        self.ax2[0].legend(fontsize=8, ncol=len(names), loc="lower center", bbox_to_anchor=(0.5, 1.0), facecolor=TH()["plot_bg"], labelcolor=TH()["fg"], framealpha=.6)
        self.ax2[0].set_ylim(0, 1.05 * float(self.eng.params.stroke.max()))
        self.ax2[2].set_ylim(-13, 13)

    def _update_actuators(self) -> None:
        e = self.eng
        s, v = e.sim.plant, e.sim
        clo = np.clip(e.params.closure(s.s), 0, 100)
        for i in range(len(e.params.actuators)):
            for k, x in enumerate((f"{s.s[i]:.1f}", f"{v.ctrl.ref[i]:.1f}", f"{clo[i]:.0f}", f"{s.tip_force[i]:.2f}", f"{s.rod_force[i]:.1f}", f"{v.V[i]:+.1f}"), 1):
                self.tab_act.item(i, k).setText("\u200e" + x)
        n = int(SET["hist"] / (2 * DT))
        if self.full["t"]:
            from itertools import islice
            tail = lambda d: np.asarray(list(islice(reversed(d), n)))[::-1]      # noqa: E731
            t = tail(self.full["t"])
            for a, lns, key in zip(self.ax2, self.ln2, "SNV"):
                y = tail(self.full[key])
                for i, ln in enumerate(lns):
                    ln.set_data(t, y[:, i])
                a.set_xlim(max(0.0, t[-1] - SET["hist"]), max(SET["hist"], t[-1]))
            self.ax2[1].set_ylim(0, max(1.4 * self.eng.params.N_limit, 1.2 * float(tail(self.full["N"]).max())))
        self.canvas2.draw_idle()

    # ------------------------------------------------------------------ page "Boards"
    def _board_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setSpacing(12)
        left = QVBoxLayout()
        self.lbl_board = QLabel()
        self.lbl_board.setAlignment(Qt.AlignCenter)
        self.lbl_board.setWordWrap(True)
        self.lbl_board.setMinimumHeight(58)
        left.addWidget(self.lbl_board)
        g = QGroupBox(T("g_setup"))
        gs = QGridLayout(g)
        gs.setContentsMargins(12, 10, 12, 10)
        gs.setHorizontalSpacing(12)
        gs.setVerticalSpacing(9)
        gs.setColumnStretch(1, 1)
        self.step_no, self.step_txt = [], []
        for i in range(5):
            n, t = QLabel(str(i + 1)), QLabel(T(f"s{i + 1}"))
            n.setFixedSize(30, 30)
            n.setAlignment(Qt.AlignCenter)
            t.setWordWrap(True)
            gs.addWidget(n, i, 0, Qt.AlignTop)
            gs.addWidget(t, i, 1)
            self.step_no.append(n)
            self.step_txt.append(t)
        self.cmb_kind = QComboBox()                              # the same choice as in the panel "Data source"
        for i in range(self.cmb_board.count()):
            self.cmb_kind.addItem(T("b_auto").capitalize() if i == 0 else self.cmb_board.itemText(i), self.cmb_board.itemData(i))
        self.cmb_kind.setCurrentIndex(self.cmb_board.currentIndex())
        self.cmb_kind.currentIndexChanged.connect(lambda i: self.set_board_type(self.cmb_kind.itemData(i)))
        self.cmb_dev, self.cmb_sig = QComboBox(), QComboBox()
        for c in sorted(CASES):
            self.cmb_dev.addItem(icon(CASE_ICON[c]), CASE_NAMES[c][SET["lang"]].split(" (")[0], c)
        self.cmb_sig.addItems(list(SOURCES))
        self.cmb_dev.activated.connect(lambda i: self._set_case(self.cmb_dev.itemData(i)))
        self.cmb_sig.activated.connect(lambda i: self.cmb_ctl.setCurrentIndex(SOURCES.index(self.cmb_sig.itemText(i))))
        h = QHBoxLayout()
        h.addWidget(self.cmb_dev, 3)
        h.addWidget(self.cmb_sig, 1)
        self.cmb_port2 = QComboBox()                             # only shown when there is more than one port
        self.cmb_port2.activated.connect(lambda i: self.connect_board(self.cmb_port2.itemData(i)))
        self.b_code = QPushButton()
        self.b_code.clicked.connect(lambda: self._save_sketch() if self._page_kind() == "other" else self._board_dialog())
        self.b_live = QPushButton(T("go_live"))
        self.b_live.clicked.connect(lambda: self.tabs.setCurrentIndex(0) if self.running or self.paused else (self._start(), self.tabs.setCurrentIndex(0)))
        for b in (self.b_code, self.b_live):
            b.setStyleSheet("QPushButton{background:#0d9488; color:white; font-weight:700; padding:6px 12px;} QPushButton:disabled{background:#cbd5e1; color:#64748b;}")
        gs.addWidget(self.cmb_kind, 0, 2)
        gs.addLayout(h, 1, 2)
        gs.addWidget(self.cmb_port2, 2, 2)
        gs.addWidget(self.b_code, 3, 2)
        gs.addWidget(self.b_live, 4, 2)
        for x in (self.cmb_kind, self.cmb_dev, self.cmb_sig, self.cmb_port2, self.b_code, self.b_live):
            x.setMinimumHeight(34)
        gs.setColumnMinimumWidth(2, 270)
        self.chk_auto = QCheckBox(T("auto_inst"))
        self.chk_auto.setChecked(SET["auto_install"])
        self.chk_auto.toggled.connect(lambda on: (SET.__setitem__("auto_install", on), save_settings()))
        gs.addWidget(self.chk_auto, 5, 0, 1, 3)
        left.addWidget(g)
        self.tab_board = QTableWidget(5, 3)
        self.tab_board.setHorizontalHeaderLabels([L(q) for q in ("Actuator", "Position [mm]", "Force [N]")])
        self.tab_board.verticalHeader().setVisible(False)
        self.tab_board.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tab_board.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        left.addWidget(self.tab_board, 1)
        self.tab_sup = QTableWidget(len(BOARDS), 4)                  # shown while no board with motors is connected
        self.tab_sup.setHorizontalHeaderLabels([T("b_sup"), *(CASE_NAMES[c][SET["lang"]].split(" (")[0] for c in (1, 2)), T("s_how")])
        self.tab_sup.verticalHeader().setVisible(False)
        self.tab_sup.verticalHeader().setDefaultSectionSize(26)
        self.tab_sup.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tab_sup.setSelectionMode(QAbstractItemView.NoSelection)
        self.tab_sup.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_sup.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tab_sup.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for r, (key, name) in enumerate(BOARDS.items()):
            for k, txt in enumerate((L(name), T("s_both" if key in CASE_BOARDS else "s_sig"), T("s_both" if key in ("esp32", "mega") else "s_sig"), T("s_here" if key in FIRMWARE_OF else "s_ide"))):
                it = QTableWidgetItem(txt)
                it.setTextAlignment(Qt.AlignCenter)
                self.tab_sup.setItem(r, k, it)
        left.addWidget(self.tab_sup, 1)
        self.chk_pc = QCheckBox(T("send_pc"))
        self.chk_pc.setToolTip(L("The board follows the classifier of the PC instead of its own classifier. It returns to its own after 2.5 s without a new state."))
        self.chk_pc.toggled.connect(lambda on: None if on else self._board_send("auto"))
        left.addWidget(self.chk_pc)
        lay.addLayout(left, 5)
        right = QVBoxLayout()
        self.side = QTabWidget()
        self.side.addTab(self._hand_tab(), T("tab_set"))
        g = QWidget()
        gl = QVBoxLayout(g)
        gl.setContentsMargins(12, 8, 12, 10)
        self.lbl_needs = QLabel()
        self.lbl_needs.setWordWrap(True)
        self.lbl_needs.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_needs.setStyleSheet("font-weight:400;")
        gl.addWidget(self.lbl_needs)
        gl.addStretch(1)
        self.side.addTab(g, T("g_needs"))
        right.addWidget(self.side, 3)
        g = QGroupBox(T("board_cmd"))
        gl = QGridLayout(g)
        gl.setContentsMargins(12, 14, 12, 12)
        for i, (txt, cmd) in enumerate((("Save open position", "cal open"), ("Save closed position", "cal close"), ("Calibrate EMG", "cal emg"), (T("use_sensor"), "test off"), (T("use_test"), "test on"), ("Run", "run"), ("E-STOP", "estop"), ("Help", "help"))):
            b = QPushButton(L(txt))
            b.setMinimumHeight(34)
            if cmd == "estop":
                b.setStyleSheet("background:#dc2626; color:white; font-weight:700;")
            b.clicked.connect(lambda _=False, c=cmd: self._board_send(c))
            gl.addWidget(b, i // 4, i % 4)
        self.ed_cmd = QLineEdit()
        self.ed_cmd.setLayoutDirection(Qt.LeftToRight)
        self.ed_cmd.setPlaceholderText("jog 1 4 200    |    cal force 2 1.0")
        self.ed_cmd.returnPressed.connect(self._board_line)
        gl.addWidget(self.ed_cmd, 2, 0, 1, 3)
        b = QPushButton(T("send"))
        b.clicked.connect(self._board_line)
        gl.addWidget(b, 2, 3)
        right.addWidget(g)
        right.addWidget(QLabel(T("board_msg")))
        self.board_log = QPlainTextEdit()
        self.board_log.setReadOnly(True)
        self.board_log.setLayoutDirection(Qt.LeftToRight)
        self.board_log.setMaximumBlockCount(500)
        self.board_log.setMaximumHeight(130)
        right.addWidget(self.board_log, 1)
        lay.addLayout(right, 6)
        return w

    def _page_kind(self) -> str:
        """Board of the page: the choice of the user, else the connected board, else the ESP32."""
        return self.board_type(self.link.port) if self.link is not None else self.board_kind if self.board_kind != "auto" else "esp32"

    def _show_steps(self) -> None:
        """Page Boards: the five steps, green when done, and what the chosen board needs."""
        kind, sig = self._page_kind(), self._control()
        self.cmb_dev.setCurrentIndex(self.cmb_dev.findData(self.case))
        self.cmb_sig.setCurrentIndex(self.cmb_sig.findText(sig))
        text = needs_text(kind, self.case, sig)
        if self._needs != text:
            self._needs = text
            self.lbl_needs.setText(text)
        d = self.link.identity if self.link is not None and self.link_ready else {}
        have = self.board_signal()
        right = self.link_ready and (not d or not d.get("case") or d["case"] == self.case) and (have == sig or have == "BOTH")
        ports = [(self.cmb_port.itemText(i), self.cmb_port.itemData(i)) for i in range(self.cmb_port.count()) if self.cmb_port.itemData(i)]
        if [self.cmb_port2.itemData(i) for i in range(self.cmb_port2.count())] != [p for _, p in ports]:
            self.cmb_port2.clear()
            for t, p in ports:
                self.cmb_port2.addItem(t, p)
        if self.link is not None:
            self.cmb_port2.setCurrentIndex(self.cmb_port2.findData(self.link.port))
        many = len(ports) > 1 or bool(ports) and self.link is None
        self.cmb_port2.setVisible(many)
        plugged = bool(ports)
        on = right and (self.running or self.paused) and self.cmb_src.currentIndex() == 2
        s3 = T("s3_many") if many and self.link is None else T("s3_ok", p=ltr(self.link.port if self.link is not None else ports[0][1])) if plugged else T("s3_no")
        asking = self.link is not None and not self.link_ready and self._board_text[0] == "wait"
        s4 = (T("s4_ok") if right else T("s4_other", c=CASE_NAMES[d["case"]][SET["lang"]].split(" (")[0] if d.get("case") else L(self.board_name()), s=have) if self.link_ready
              else T("s4_wait") if asking else T("s4_no") if self._board_text[0] == "bad" and plugged else T("s4_hint"))
        if self.job is not None:
            s4 = T("s4_auto", p=int(100 * self.job.share))
        s5 = T("s5_ok") if on else T("s5_stop") if right else T("s5_no")
        done = (True, True, plugged, right, on)
        th = TH()
        for i, (n, t, ok) in enumerate(zip(self.step_no, self.step_txt, done)):
            now = not ok and all(done[:i])
            n.setText("\u2713" if ok else str(i + 1))
            n.setStyleSheet(f"background:{'#15803d' if ok else '#2563eb' if now else th['bg']}; color:{'white' if ok or now else th['muted']}; border-radius:15px; font-weight:700; font-size:14px;")
            sub = {0: L(self.board_name()) if self.link_ready else "", 2: s3, 3: s4, 4: s5}.get(i, "")
            t.setText(f"<b>{T(f's{i + 1}')}</b>" + (f"<br><span style='color:{'#15803d' if ok else th['muted']}; font-weight:400;'>{sub}</span>" if sub else ""))
        self.b_code.setText(T("b_save") if kind == "other" else T("b_install"))
        self.b_code.setEnabled(self.job is None and (kind == "other" or plugged))
        self.b_live.setText(T("go_live") if on or not right else T("start"))
        self.b_live.setEnabled(right)

    def _board_send(self, cmd: str) -> None:
        if self.link is not None and not self.link.error:
            self.link.send(cmd)
            self.board_log.appendPlainText("> " + cmd)
        else:
            self.statusBar().showMessage(T("b_wait"))

    def _board_line(self) -> None:
        if self.ed_cmd.text().strip():
            self._board_send(self.ed_cmd.text().strip())
            self.ed_cmd.clear()

    def _board_dialog(self) -> None:
        d = BoardDialog(self)
        d.setAttribute(Qt.WA_DeleteOnClose)
        d.open()                                                     # does not block: the E-STOP and the plots go on
        self.dialog = d

    def _save_sketch(self, folder=None) -> None:
        """Copy the Arduino code of the chosen board to Exports/Arduino_Code."""
        self._copy_sketch(sketch_of(self._page_kind(), self.case, self._control()), folder)

    def _copy_sketch(self, src: Path, folder=None) -> Path | None:
        out = Path(folder) if folder else export_folder() / "Arduino_Code"
        try:
            shutil.copytree(src, out / src.name, dirs_exist_ok=True)
        except OSError as exc:
            self._export_failed(out / src.name, exc)
            return None
        self.statusBar().showMessage(T("d_saved", p=out / src.name))
        if folder is None:
            self._export_done(out / src.name)
        return out / src.name

    # ---- connection: the run starts by itself when a board is plugged in
    def board_type(self, port) -> str:
        """Type chosen by the user, else the type that belongs to the program or to the USB chip of the board."""
        if self.board_kind != "auto":
            return self.board_kind
        if self.link is not None and self.link.port == port and self.link.identity:
            kind = KIND_OF_ID.get(self.link.identity["board"], "other")
            return "nano" if kind == "uno" and self._ports.get(port, ())[:1] != ("uno",) else kind
        return (self._ports.get(port) or ("uno",))[0]

    def set_board_type(self, kind: str) -> None:
        self.board_kind = kind
        for c in (self.cmb_board, self.cmb_kind):
            c.blockSignals(True)
            c.setCurrentIndex(max(0, c.findData(kind)))
            c.blockSignals(False)
        self._ports = {p: g for p, g in self._ports.items() if self.link is not None and p == self.link.port}      # look at the other ports again

    def connect_board(self, port) -> None:
        if not port or self.board_hold:
            return
        self.disconnect_board()
        self.eeg_in.clear()
        self.emg_in.clear()
        self.link, self.link_ready = BoardLink(port, self.eeg_in, self.emg_in), False
        self._link_t = time.monotonic()
        self.link.start()
        self._board_text = ("wait", T("b_ask", p=port))
        self._show_board()

    def disconnect_board(self) -> None:
        if self.link is not None:
            self.link.close()
            self._ports.pop(self.link.port, None)                    # the next look finds it as a new board
        self.link, self.link_ready, self._board_stopped = None, False, False
        self._board_text = ("none", "")

    def _scan(self) -> None:
        """Called 2.5 times per second: new boards, lost boards, answer of the board."""
        found = {p: g for p, _, g in self.watch.found}
        now = time.monotonic()
        self._pulled.update(dict.fromkeys(found, now))
        self._installed = {p for p in self._installed if now - self._pulled.get(p, 0) < 8}      # plugged again = a new board
        if self.job is not None:
            self._poll_install()
            self._show_board()
            return
        if [self.cmb_port.itemData(i) for i in range(self.cmb_port.count())] != (list(found) or [None]):
            self.cmb_port.blockSignals(True)
            self.cmb_port.clear()
            for p, text, _ in self.watch.found:
                self.cmb_port.addItem(text if p in text else f"{p}   {text}", p)
            if not found:
                self.cmb_port.addItem(T("b_none"), None)
            self.cmb_port.blockSignals(False)
        if self.link is None and not self.board_hold:
            new = [p for p, g in found.items() if p not in self._ports and (g or self.board_kind != "auto")]
            self._ports = found
            if new:
                if is_drive(new[0]):                             # an empty Raspberry Pi Pico shows itself as a USB drive
                    if self._may_install(new[0]):
                        self.auto_install(new[0], found[new[0]][0])
                    return
                self.connect_board(new[0])
        link = self.link
        if link is None:
            self._show_board()
            return
        i = self.cmb_port.findData(link.port)
        if i >= 0 and i != self.cmb_port.currentIndex():
            self.cmb_port.setCurrentIndex(i)
        if link.error:
            lost, err, port = self.link_ready, link.error, link.port
            self.disconnect_board()
            if port in found and not lost:                           # used by another program: wait until the user acts
                self._ports[port] = found[port]
            self._board_text = ("bad", T("b_gone") if lost else T("b_err", p=port, e=err))
            if lost:
                self._console_add("board disconnected")
            self.statusBar().showMessage(self._board_text[1])
        elif not self.link_ready:
            if link.identity or (link.lines > 100 and time.monotonic() - self._link_t > 5):      # the second kind: an older program that only sends EEG
                self._board_ready()
            elif self._board_text[0] == "wait" and time.monotonic() - self._link_t > 6.5 and self._may_install(link.port) and (self.board_kind != "auto" or found.get(link.port)):
                self.auto_install(link.port, None if self.board_kind == "auto" else self.board_kind)
            elif time.monotonic() - self._link_t > 13 and self._board_text[0] == "wait":
                self._board_text = ("bad", T("b_noprog", p=link.port))
                self.statusBar().showMessage(self._board_text[1])
                if self._idle():
                    self._board_dialog()
        else:
            self._board_state()
        self._show_board()

    def _may_install(self, port) -> bool:
        return SET["auto_install"] and port not in self._installed and self._idle() and not self.board_hold

    def auto_install(self, port, board) -> None:
        """Write the code of the chosen case and signal to the board. Nothing has to be typed or pressed."""
        case, signal = self.case, self._control()
        self._installed.add(port)
        guesses = self._ports.get(port, ())
        self.disconnect_board()
        self.board_hold = True

        def work(progress):
            kind = board or detect(port, guesses)
            if kind is None or kind not in FIRMWARE_OF:
                raise ValueError(T("d_find_no"))
            install(port, kind, case, signal, progress)
            return kind
        self.job = Job(work)
        self.job.port = port
        self.job.start()
        self._board_text = ("wait", T("auto_start", b=L(BOARDS.get(board or "other"))) if board else T("d_find_run"))
        self._console_add("installing the code of the board")

    def _poll_install(self) -> None:
        job = self.job
        if not job.done:
            self._board_text = ("wait", T("s4_auto", p=int(100 * job.share)))
            return
        self.job, self.board_hold = None, False
        if job.error:
            self._board_text = ("bad", T("auto_fail", e=job.error))
            self._ports[job.port] = self._ports.get(job.port, ())        # wait until it is plugged in again
            self.statusBar().showMessage(self._board_text[1])
            return
        self._console_add("code installed and checked")
        self._board_text = ("none", "")
        self._ports.pop(job.port, None)                              # the next look connects it as a new board

    def _idle(self) -> bool:
        """No run that must not be interrupted, and no open window."""
        return (not self.running or self.cmb_src.currentIndex() == 2) and QApplication.activeModalWidget() is None

    def board_signal(self) -> str:
        """Signal that the connected board sends: EEG, EMG, BOTH, or "" without a board."""
        return "" if self.link is None or not self.link_ready else self.link.identity.get("signal", "EEG")

    def board_name(self) -> str:
        return ID_NAMES.get(self.link.identity.get("board", "OTHER"), "Other board") if self.link is not None else ""

    def _board_ready(self) -> None:
        self.link_ready = True
        d = self.link.identity
        kind = self.board_type(self.link.port)
        old = bool(d) and d.get("version", "") < FW_VERSION and kind in FIRMWARE_OF
        other_case = d.get("case") and self.stack.currentWidget() is self.gui_page and (d["case"] != self.case or d.get("signal") != self._control())
        if (old or other_case) and self._may_install(self.link.port):          # the person chose something else: change the code by itself
            self.auto_install(self.link.port, kind)
            return
        if self.btn_estop.isChecked():
            self.link.send("estop")
        if not self._idle():                                         # a recording or the demo goes on, the board waits
            return
        if d.get("case"):
            self._go_gui(d["case"])
            if not (self._control() == "EEG+EMG" and d.get("signal") == "EEG"):
                self.cmb_ctl.setCurrentIndex(SOURCES.index(d.get("signal", "EEG")))
        else:
            self._go_gui(self.case)
            want = {"EEG+EMG": "BOTH"}.get(self._control(), self._control())
            if d:
                self.link.send("signal " + want.lower())
                d["signal"] = want
        self.cmb_src.setCurrentIndex(2)
        self._start()
        self._send_hand()
        self._console_add("board connected")
        if self.chat is not None and self.chat.isVisible():
            self.chat.say(T("as_connected", b=L(self.board_name())), ("stop", "faster", "stronger", "tune"))

    def _board_state(self) -> None:
        link = self.link
        test = link.identity.get("test")
        self._board_text = ("test" if test else "good", T("ok_line", b=ltr(f"{L(self.board_name())} ({link.port})")) + ("" if test is None else ":  " + (T("b_test") if test else T("b_sensor"))))
        st = link.status
        if st and not self._board_stopped and time.monotonic() - self._estop_t > 1.2:            # the E-STOP button of the board also stops the program
            pressed = st["mode"] == "E-STOP"
            if pressed and not self.btn_estop.isChecked():
                self._estop_board = True
                self._set_estop(True)
                self._console_add("E-STOP pressed on the board")
            elif not pressed and self._estop_board:
                self._set_estop(False)
                self._estop_board = False

    def _show_board(self) -> None:
        kind, text = self._board_text
        if self.gui_page is None or not hasattr(self, "chip"):
            return
        text = text or T("b_none")
        col = {"none": "#64748b", "wait": "#2563eb", "good": "#15803d", "test": "#b45309", "bad": "#b91c1c"}[kind]
        short = text if len(text) < 92 else text[:90] + "..."
        if self.chip.text() != "\u25CF  " + short:
            self.chip.setText("\u25CF  " + short)
            self.chip.setToolTip(text)
            self.chip.setStyleSheet(f"QPushButton{{background:{col}; color:white; border:none; border-radius:9px; padding:3px 12px; font-weight:600;}}")
            self.lbl_link.setText(text if kind != "none" else T("b_search"))
            self.lbl_link.setStyleSheet(f"background:{col}; color:white; font-weight:600; border-radius:7px; padding:6px;")
        if self.welcome is not None:
            self.welcome.board.setText(T("b_search") if kind == "none" else text)
            self.welcome.board.setStyleSheet(f"background:{col if kind != 'none' else TH()['panel']}; color:{'white' if kind != 'none' else TH()['muted']}; border-radius:9px; font-size:14px; font-weight:600; padding:6px;")

    def _show_pill(self) -> None:
        if self.job is not None:
            state = ("#2563eb", T("pill_inst", p=int(100 * self.job.share)))
        elif self.link is not None and self.link_ready:
            state = ("#15803d", T("pill_on", b=self.board_name().replace("Arduino ", "").split(" / ")[0]))
        elif self.link is not None and self._board_text[0] == "wait":
            state = ("#2563eb", T("pill_wait"))
        else:
            state = ("#b91c1c", T("pill_off"))
        if state != self._pill_state:
            self._pill_state = state
            self.pill.setText("\u25CF  " + state[1])
            self.pill.setStyleSheet(f"QPushButton{{background:{state[0]}; color:white; border:none; border-radius:8px; padding:2px 14px; font-weight:700; font-size:13px;}}")

    def _update_board(self) -> None:
        """Page Boards."""
        self._show_steps()
        link, (kind, text) = self.link, self._board_text
        while link is not None and link.messages:
            self.board_log.appendPlainText(link.messages.popleft())
        st = link.status if link is not None and self.link_ready else {}
        col = {"none": "#64748b", "wait": "#2563eb", "good": "#15803d", "test": "#b45309", "bad": "#b91c1c"}[kind]
        lines = [text or T("b_none")]
        if st:
            lines.append(f"{L(st['mode'])}      |      {ltr(format(st['battery'], '.1f') + ' V')}      |      {ltr(format(st['t'], '.0f') + ' s')}" if st["pos"] else T("b_noact"))
            if st["mode"] in ("E-STOP", "WATCHDOG", "SIGNAL-LOST", "SENSOR-FAULT"):
                col = "#b91c1c"
        elif kind == "none":
            lines.append(T("b_search"))
        if kind == "test" and col == "#b45309":                  # read correctly, only without a sensor
            col = "#15803d"
        self.lbl_board.setText("\n".join(lines))
        self.lbl_board.setStyleSheet(f"background:{col}; color:white; font-weight:700; border-radius:8px; padding:6px;")
        names, pos = self.eng.params.actuators, st.get("pos", [])
        self.tab_board.setVisible(bool(pos))
        self.tab_sup.setVisible(not pos)
        self.tab_board.setRowCount(len(pos))
        for i, (x, f) in enumerate(zip(pos, st.get("force", []))):
            for k, v in enumerate((L(names[i]) if len(names) == len(pos) else f"{L('Actuator')} {i + 1}", f"{x:.1f}", f"{f:.2f}")):
                self.tab_board.setItem(i, k, QTableWidgetItem(v))

    # ------------------------------------------------------------------ page "Runs"
    RUN_COLS = ("No.", "Time", "Device", "Signal", "Condition", "Duration [s]", "Grasps", "Time to contact [s]", "Peak fingertip [N]", "Peak actuator [N]", "Longest release [s]")

    def _runs_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        h = QHBoxLayout()
        h.addWidget(QLabel(T("runs_hint")), 1)
        for txt, fn in ((T("save_table"), self._save_runs), (T("clear"), self._clear_runs)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, f=fn: f())
            h.addWidget(b)
        lay.addLayout(h)
        self.tab_runs = QTableWidget(0, len(self.RUN_COLS))
        self.tab_runs.setHorizontalHeaderLabels([L(q) for q in self.RUN_COLS])
        self.tab_runs.verticalHeader().setVisible(False)
        self.tab_runs.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tab_runs.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tab_runs.setSelectionMode(QAbstractItemView.MultiSelection)
        self.tab_runs.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_runs.itemSelectionChanged.connect(self._compare_runs)
        lay.addWidget(self.tab_runs, 4)
        self.fig3 = Figure(figsize=(9, 4), tight_layout=True)
        self.ax3 = list(self.fig3.subplots(1, 2))
        self.canvas3 = FigureCanvas(self.fig3)
        lay.addWidget(self.canvas3, 5)
        for r in self.runs:
            self._runs_row(r)
        self._compare_runs()
        return w

    def _runs_row(self, r: dict) -> None:
        i = self.tab_runs.rowCount()
        self.tab_runs.insertRow(i)
        for k, v in enumerate(r["row"]):
            it = QTableWidgetItem(L(str(v)))
            it.setTextAlignment(Qt.AlignCenter)
            self.tab_runs.setItem(i, k, it)

    def _metrics(self) -> dict:
        h = self.full
        return run_metrics(*(np.asarray(h[k]) for k in ("t", "q", "F", "N", "P")), list(h["mode"]), self.eng.params.N_limit, self.eng.params.F0)

    def _store_run(self) -> None:
        """Add the run that just ended to the page "Runs"."""
        if self._stored:                                         # already done by Stop
            return
        h, seen = self.full, self._seen
        self._seen_run, self._seen = seen, {}
        if len(h["t"]) < 3.0 / (2 * DT):
            return
        m = self._metrics()
        rel = [v for _, v in m["release"]]
        ctl = list(dict.fromkeys(c for c, _ in seen))
        cond = list(dict.fromkeys(c for _, c in seen if c != "normal"))
        row = (len(self.runs) + 1, time.strftime("%H:%M:%S"), self.eng.params.name, " then ".join(ctl), ", ".join(cond) or "normal", f"{m['duration']:.1f}", m["grasps"],
               f"{np.mean(m['close']):.2f}" if m["close"] else "-", f"{m['peak_F']:.2f}", f"{m['peak_P']:.1f}", f"{max(rel):.2f}" if rel else "-")
        self.runs.append({"row": row, "t": np.asarray(h["t"])[::5], "q": np.clip(np.asarray(h["q"])[::5], 0, 100), "F": np.asarray(h["F"])[::5]})
        self._runs_row(self.runs[-1])
        ck = [c[3] for c in checks(m) if c[3] != "n/a"]
        save_session(self.case, time=time.strftime("%Y-%m-%d %H:%M"), control=" + ".join(ctl) if "EEG+EMG" not in ctl else "EEG+EMG", grasps=m["grasps"], force=round(float(m["peak_F"]), 2),
                     duration=round(float(m["duration"]), 1), checks=f"{ck.count('PASS')}/{len(ck)}")

    def _compare_runs(self) -> None:
        sel = sorted({i.row() for i in self.tab_runs.selectedIndexes()})
        for a, yl, ti in zip(self.ax3, ("closure [%]", "mean fingertip force [N]"), ("Closure", "Fingertip force")):
            a.clear()
            a.set_ylabel(L(yl)); a.set_xlabel(L("time [s]")); a.set_title(L(ti))
        for k, i in enumerate(sel[:5]):
            r = self.runs[i]
            for a, key in zip(self.ax3, "qF"):
                a.plot(r["t"], r[key], color=ACT_COLORS[k], lw=1.2, label=f"{L('run')} {r['row'][0]}: {r['row'][3]}, {L(r['row'][4])}")
        self._style_axes(self.fig3, self.ax3)
        if sel:
            self.ax3[0].legend(fontsize=8, facecolor=TH()["plot_bg"], labelcolor=TH()["fg"])
        self.canvas3.draw_idle()

    def _save_runs(self, path=None) -> None:
        if not self.runs:
            return
        p = Path(path) if path is not None else self._free_name(export_folder() / time.strftime("Runs_%Y%m%d.csv"))
        try:
            with open(p, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows([self.RUN_COLS, *(r["row"] for r in self.runs)])
        except OSError as exc:
            self._export_failed(p, exc)
            return
        self._export_done(p.parent, p) if path is None else self.statusBar().showMessage(T("exported", p=p))

    def _clear_runs(self) -> None:
        self.runs.clear()
        self.tab_runs.setRowCount(0)
        self._compare_runs()

    # ------------------------------------------------------------------ gains, control signal, results
    def _set_gain(self, name, val, lab, nm) -> None:
        setattr(self.eng.sim.ctrl.pid, name, val)
        lab.setText(f"{nm} = {val:.2f} V" + {"Kp": "/mm", "Ki": "/(mm s)", "Kd": " s/mm"}[nm])

    def _show_gains(self) -> None:
        """Move the sliders to the gains in use (after a change of device)."""
        pid = self.eng.sim.ctrl.pid
        for (nm, (sl, hi)), val in zip(self.pid_sl.items(), (pid.kp, pid.ki, pid.kd)):
            sl.blockSignals(True)
            sl.setValue(int(round(min(1.0, val / hi) * 1000)))
            sl.blockSignals(False)
            self._set_gain(nm.lower(), val, self.pid_lbl[nm], nm)

    def _reset_gains(self) -> None:
        pid = self.eng.sim.ctrl.pid
        pid.kp, pid.ki, pid.kd = self._pid_default
        self._show_gains()

    def _control(self) -> str:
        return SOURCES[max(0, self.cmb_ctl.currentIndex())]

    def _on_control(self) -> None:
        ctl = self._control()
        self.eng.set_control(ctl)
        if ctl == "EMG" and self.cmb_src.currentIndex() == 0:    # no recording is needed for the muscle
            self._src_eeg = 0
            self.cmb_src.setCurrentIndex(1)
        elif ctl == "EEG" and self._src_eeg == 0 and self.cmb_src.currentIndex() == 1 and not self.running:
            self.cmb_src.setCurrentIndex(0)
        if ctl == "EEG":
            self.sl_emg.setValue(0)
            self.chk_emg.setChecked(False)
        elif self.cmb_src.currentIndex() == 1:
            if self.stopped:
                self._reset()
            self.running, self.paused = True, False
        self._match_board()
        self._adapt()

    def _match_board(self) -> None:
        """The board and the screen must use the same signal."""
        have, want = self.board_signal(), self._control()
        if self.cmb_src.currentIndex() != 2 or not have:
            return
        if self.link.identity.get("case") == 0:                          # program for every board: it sends what we ask for
            want = {"EEG+EMG": "BOTH"}.get(want, want)
            self.link.send("signal " + want.lower())
            self.link.identity["signal"] = want
        elif have != want and not (want == "EEG+EMG" and have == "EEG"):
            self.statusBar().showMessage(T("b_wrong", s=have, w="EEG" if want != "EMG" else "EMG"))

    EEG_ROWS = ("sampling rate fs [Hz]", "window quality", "probability Relaxed", "probability Focused", "probability Sleepy", "confidence")

    def _adapt(self) -> None:
        """Show only what belongs to the chosen control signal and data source; the rest of the page becomes larger."""
        ctl, src = self._control(), self.cmb_src.currentIndex()
        eeg, emg = ctl != "EMG", ctl != "EEG"
        live = src == 2 and self.board_signal() in ("EMG", "BOTH")   # the board measures the muscle, no slider
        self.lbl_emg.setVisible(emg)
        for w in (self.sl_emg, self.chk_emg):
            w.setVisible(emg and not live)
        for w in self.w_rec:
            w.setVisible(src == 0)
        for w in self.w_serial:
            w.setVisible(src == 2)
        self.g_manual.setVisible(src == 1 and eeg)
        self.cmb_src.setItemText(1, T("src1") if eeg else T("src1_emg"))
        self.cmb_src.model().item(0).setEnabled(eeg)
        hidden = set() if emg else {"EMG command [0-1]"}
        if not eeg or src == 1:                                  # no EEG window: no features, probabilities or quality
            hidden.update(self.EEG_ROWS, (r for r in self.rows if r.startswith("feat: ")))
        for i, r in enumerate(self.rows):
            self.table.setRowHidden(i, r in hidden)
        n = len(self.rows) - len(hidden)
        self.table.setMaximumHeight(self.table.horizontalHeader().sizeHint().height() + 6 + n * self.table.rowHeight(0))
        self.table.setMinimumHeight(min(self.table.maximumHeight(), 340))
        # plots
        manual = eeg and src == 1
        self.lE.set_visible(not manual)
        self.lS.set_visible(manual)
        self.lU.set_visible(emg)
        if manual:
            self.axE.set_ylabel(L("mental state"))
            self.axE.set_yticks([0, 1, 2])
            self.axE.set_yticklabels([L(STATE_NAMES[k]) for k in range(3)])
            self.axE.set_ylim(-0.4, 2.4)
        else:
            self.axE.set_ylabel(L("EEG [V]"))
            self.axE.yaxis.set_major_locator(AutoLocator())
            self.axE.yaxis.set_major_formatter(ScalarFormatter())
        show = [a for a, on in ((self.axE, eeg), (self.axU, emg), (self.axQ, True), (self.axF, True)) if on]
        gs = GridSpec(len(show), 1, figure=self.fig)
        for a in (self.axE, self.axU, self.axQ, self.axF):
            a.set_visible(a in show)
            a.set_subplotspec(gs[show.index(a) if a in show else 0])
            a.set_xlabel(L("time [s]") if a is show[-1] else "")
        self.canvas.draw_idle()
        if self.present is not None:
            self.present.setup()

    def _on_effort(self, v: int) -> None:
        self.eng.sim.effort = v / 100.0
        self.lbl_emg.setText(f"{T('effort')}: {v}\u00a0%")

    def _load_cad_frames(self):
        d = HERE / CASES[self.case]["frames"]
        fr = sorted(d.glob("f*.png")) if d.exists() else []
        return [QPixmap(str(p)) for p in fr]

    def _frame_index(self, closure: float) -> int:
        return int(round(min(max(closure, 0.0), 100.0) / 100.0 * (len(self.cad_frames) - 1)))

    def _results_tab(self) -> QWidget:
        """Every result figure of the project with its explanation (software/eegbio/results.py)."""
        th = TH()
        w = QWidget()
        lay = QVBoxLayout(w)
        self.res = [f for f in FIGURES if (ROOT / "11_Results" / f[0]).exists()]
        ar = SET["lang"] == "ar"
        h = QHBoxLayout()
        self.cmb_res = QComboBox()
        self.cmb_res.addItems([f"{i}.  {f[3] if ar else f[1]}" for i, f in enumerate(self.res, 1)])
        self.cmb_res.setMaxVisibleItems(20)
        self.cmb_res.setMinimumHeight(34)
        h.addWidget(self.cmb_res, 1)
        for txt, step in ((T("prev"), -1), (T("next"), 1)):
            b = QPushButton(txt)
            b.setMinimumHeight(34)
            b.clicked.connect(lambda _=False, d=step: self.cmb_res.setCurrentIndex((self.cmb_res.currentIndex() + d) % max(1, len(self.res))))
            h.addWidget(b)
        lay.addLayout(h)
        self.res_cap = QLabel()
        self.res_cap.setWordWrap(True)
        self.res_cap.setStyleSheet(f"background:{th['panel']}; border:1px solid {th['grid']}; border-radius:9px; padding:10px; font-size:14px;")
        lay.addWidget(self.res_cap)
        self.res_lbl = QLabel()
        self.res_lbl.setAlignment(Qt.AlignCenter)
        self.res_lbl.setStyleSheet("background:white;")              # the figures have a white background
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(self.res_lbl)
        sa.setStyleSheet(f"QScrollArea{{border:1px solid {th['grid']}; border-radius:9px; background:white;}}")
        lay.addWidget(sa, 1)
        self.cmb_res.currentIndexChanged.connect(self._show_result)
        self._show_result(0)
        return w

    def _show_result(self, i: int) -> None:
        if 0 <= i < len(self.res):
            f = self.res[i]
            self.res_cap.setText(f[4] if SET["lang"] == "ar" else f[2])
            pm = QPixmap(str(ROOT / "11_Results" / f[0]))
            self.res_lbl.setPixmap(pm.scaledToWidth(min(1150, pm.width()), Qt.SmoothTransformation))

    def _console_add(self, msg: str) -> None:
        """`msg` is English and goes to the exported files; the screen shows it in the chosen language."""
        self.events.append((self.eng.t, msg))
        self.console.appendPlainText(f"‎{self.eng.t:.1f} s‎     " + ": ".join(L(p) for p in msg.split(": ")))

    def _demo_start(self) -> None:
        self.cmb_src.setCurrentIndex(1)
        self._start()
        ctl = self._control()
        if ctl == "EEG":
            self.demo = [(1, "state", 1), (6, "state", 0), (9, "state", 1), (13, "estop", True), (14.5, "estop", False), (18, "state", 2), (21, "state", 1),
                         (25, "lost", None), (28, "state", 1), (30, "stop", None)]
        elif ctl == "EMG":
            self.demo = [(1, "effort", 40), (7, "effort", 0), (10, "effort", 90), (14, "estop", True), (15.5, "estop", False), (17, "effort", 0), (20, "effort", 60),
                         (24, "emg_off", True), (26, "emg_off", False), (30, "effort", 0), (31, "stop", None)]
        else:                                     # the muscle starts the grasp, EEG keeps it when the muscle gets tired
            self.demo = [(0.5, "state", 0), (2, "effort", 60), (4, "state", 1), (8, "effort", 40), (11, "effort", 15), (14, "effort", 5), (20, "state", 0),
                         (24, "effort", 80), (25, "state", 1), (30, "effort", 0), (31, "state", 0), (33, "stop", None)]
        self.demo_i = 0
        self.console.clear()
        self.events.clear()
        self.statusBar().showMessage(T("demo_on"))

    def _demo_step(self) -> None:
        d = getattr(self, "demo", None)
        if not d or self.demo_i >= len(d):
            return
        t, kind, arg = d[self.demo_i]
        if self.eng.t < t:
            return
        self.demo_i += 1
        if kind == "state":
            self._manual(arg)
        elif kind == "lost":
            self._manual(None, True)
        elif kind == "estop":
            if arg:
                self._demo_stop = not self.btn_estop.isChecked()
                self.btn_estop.setChecked(True)
            elif self._demo_stop:                                # the demo releases only its own E-STOP
                self._demo_stop = False
                self.btn_estop.setChecked(False)
        elif kind == "effort":
            self.sl_emg.setValue(arg)
        elif kind == "emg_off":
            self.chk_emg.setChecked(arg)
        elif kind == "stop":
            self._stop()

    def _run_name(self) -> str:
        """One folder for every run: device, signal, start time."""
        self._run_stamp = self._run_stamp or time.strftime("%Y%m%d_%H%M%S")
        return f"Case{self.case}_{self.eng.control}_{self._run_stamp}"

    @staticmethod
    def _free_name(p: Path) -> Path:
        """An earlier export of the same run is kept: Run_Report.pdf, Run_Report_2.pdf, ..."""
        n, q = 1, p
        while q.exists():
            n += 1
            q = p.with_name(f"{p.stem}_{n}{p.suffix}")
        return q

    def _export_done(self, folder: Path, file=None) -> None:
        """Shows where the files are; does not block the run."""
        self.statusBar().showMessage(T("exported", p=file or folder))
        box = QMessageBox(QMessageBox.Information, T("ex_title"), T("ex_done"), QMessageBox.NoButton, self)
        moved = "" if folder.is_relative_to(OUT_BASE) else "\n\n" + T("ex_moved")
        box.setInformativeText(str(folder) + (f"\n{Path(file).name}" if file else "") + moved)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if file is not None:
            box.addButton(T("ex_open"), QMessageBox.ActionRole).clicked.connect(lambda: self._show_path(file))
        box.addButton(T("open_folder"), QMessageBox.ActionRole).clicked.connect(lambda: self._show_path(folder))
        box.addButton(T("d_close"), QMessageBox.RejectRole)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.setModal(False)
        box.show()
        self.export_box = box

    def _export_failed(self, p: Path, error: OSError) -> None:
        self.statusBar().showMessage(str(error))
        box = QMessageBox(QMessageBox.Warning, T("export_grp"), T("ex_fail", p=p, e=error), QMessageBox.Ok, self)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.setModal(False)
        box.show()

    @staticmethod
    def _show_path(p) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _report_dialog(self, sections: bool):
        """Ask for the names and the notes, and for the sections of the PDF report. Returns the sections or None (cancelled)."""
        dlg = QDialog(self)
        dlg.setWindowTitle(T("export_grp"))
        dlg.setMinimumWidth(480)
        f = QFormLayout(dlg)
        ed = {}
        for key, txt in (("operator", "Operator"), ("subject", "Subject code (no names)"), ("reviewer", "Reviewed by")):
            ed[key] = QLineEdit(SESSION[key])
            f.addRow(L(txt), ed[key])
        notes = QPlainTextEdit(SESSION["notes"])
        notes.setMaximumHeight(90)
        f.addRow(L("Notes"), notes)
        boxes = {}
        for key, txt in (("logos", "University and faculty logos"), ("plots", "Signals of the run"), ("cad", "Device views (CAD)"), ("events", "Event log"), ("sign", "Signature fields")) if sections else ():
            boxes[key] = QCheckBox(L(txt))
            boxes[key].setChecked(True)
            f.addRow(boxes[key])
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(T("export_grp"))
        bb.button(QDialogButtonBox.Cancel).setText(T("cancel"))
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        f.addRow(bb)
        if dlg.exec_() != QDialog.Accepted:
            return None
        SESSION.update({k: e.text().strip() for k, e in ed.items()}, notes=notes.toPlainText().strip())
        save_settings()
        return {k: b.isChecked() for k, b in boxes.items()}

    def _run_data(self) -> dict:
        """Everything the exported files need. All of them are English."""
        import base64
        e, h, pid = self.eng, self.full, self.eng.sim.ctrl.pid
        src = self.cmb_src.currentIndex()
        d = HERE / CASES[self.case]["frames"]
        fr = sorted(d.glob("f*.png"))
        cond = list(dict.fromkeys(c for _, c in (self._seen_run if self._stored else self._seen) if c != "normal")) or ["Normal, no fault"]
        data = {k: np.asarray(h[k]) for k in ("t", "q", "ref", "F", "N", "P", "S", "V", "U")}
        now = time.localtime()
        source = TXT["en"][f"src{src}"] if src != 1 else {"EEG": "Manual states (no EEG)", "EMG": "Muscle slider (simulated EMG)"}.get(e.control, "Manual states and muscle slider (simulated)")
        what = self.cmb_rec.currentText() if src == 0 else self._board_label if src == 2 else "-"
        data.update(report_no=time.strftime(f"RR-C{self.case}-%Y%m%d-%H%M%S", now), date=time.strftime("%d %B %Y, %H:%M", now), title=PROJECT_TITLE,
                    institution=[INFO["University"], INFO["Faculty"] + ", " + INFO["Department"], INFO["Course"]],
                    logos=[base64.b64decode(LOGOS_B64[k]) for k in ("university_logo", "faculty_logo")], color=CASES[self.case]["color"], device=CASE_NAMES[self.case]["en"].split(" (")[0],
                    control=e.control, source=source, recording=what, version=f"Application {VERSION}", emg_real=self._emg_real,
                    gains=f"{pid.kp:.2f} V/mm, {pid.ki:.2f} V/(mm s), {pid.kd:.2f} V s/mm", fs=float(e.fs), mode=list(h["mode"]), state=list(h["state"]), eeg=np.asarray(self.eeg_full),
                    emg_on=e.sim.emg.ON, emg_off=e.sim.emg.OFF, actuators=e.params.actuators, stroke=e.params.stroke, force_limit=e.params.N_limit, force_stall=e.params.F0,
                    views=[fr[0], fr[self._frame_index(float(data["q"].max()))]] if fr else None, events=list(self.events), conditions=", ".join(cond), **SESSION)
        return data

    def _export_one(self, kind: str, write, path) -> bool:
        """`write(path, data, sections)` makes the file in the folder of the run. With `path` nothing is asked. Returns True when the file was written."""
        if len(self.full["t"]) < 3:
            self.statusBar().showMessage(T("no_run"))
            return False
        opt = self._report_dialog(kind == "pdf") if path is None else {}
        if opt is None:
            return False
        p = Path(path) if path is not None else self._free_name(export_folder() / self._run_name() / EXPORT_NAMES[kind])
        QApplication.setOverrideCursor(Qt.WaitCursor)
        error = None
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            write(p, self._run_data(), opt)
        except OSError as exc:                                   # protected folder, full disk, file open in Excel
            error = exc
        finally:
            QApplication.restoreOverrideCursor()
        if error is not None:
            self._export_failed(p, error)
            return False
        if path is None:
            self._export_done(p.parent, p)
        else:
            self.statusBar().showMessage(T("exported", p=p))
        return True

    def _export_pdf(self, path=None) -> bool:
        return self._export_one("pdf", build_report, path)

    def _export_xlsx(self, path=None) -> bool:
        return self._export_one("xlsx", lambda p, d, _: build_xlsx(p, d), path)

    def _export_csv(self, path=None) -> bool:
        return self._export_one("csv", lambda p, d, _: build_csv(p, d), path)

    def _export_image(self, path=None) -> bool:
        return self._export_one("png", lambda p, d, _: build_image(p, d), path)

    def _export_all(self, folder=None) -> None:
        """One folder with the PDF report, the Excel file, the CSV and the image of the run."""
        if len(self.full["t"]) < 3:
            self.statusBar().showMessage(T("no_run"))
            return
        if folder is None and self._report_dialog(False) is None:
            return
        out = Path(folder) if folder else export_folder() / self._run_name()
        done = [fn(out / name if folder else self._free_name(out / name)) for name, fn in zip(EXPORT_NAMES.values(), (self._export_pdf, self._export_xlsx, self._export_csv, self._export_image))]
        if folder is None and all(done):
            self._export_done(out)

    def _open_folder(self) -> None:
        self._show_path(export_folder())

    # ------------------------------------------------------------------ source handling
    def _refresh_recordings(self) -> None:
        self.cmb_rec.clear()
        for f in sorted(Path(RAW_DIR).glob("*.csv")):
            self.cmb_rec.addItem(f.stem, str(f))

    def _browse(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, L("Open EEG CSV"), str(RAW_DIR), "CSV (*.csv)")
        if f:
            self.cmb_rec.insertItem(0, Path(f).stem, f)
            self.cmb_rec.setCurrentIndex(0)

    def _on_source(self) -> None:
        self.cmb_ctl.setItemText(SOURCES.index("EMG"), T("ctl_EMG_board" if self.cmb_src.currentIndex() == 2 else "ctl_EMG"))
        if self._control() == "EEG":
            self._src_eeg = self.cmb_src.currentIndex()
        self._adapt()
        self._reset()

    def _reset(self) -> None:
        self._store_run()
        self.running = self.paused = self.stopped = self._stored = False
        self._opening = 0.0
        self._run_stamp = ""
        self.events.clear()
        self.eng.reset(37.0)
        self.eng.drive = self.chk_drive.isChecked()
        self.eeg.clear()
        self.eeg_full.clear()
        self._prev = (None, None, None)
        for d in (*self.hist.values(), *self.full.values()):
            d.clear()
        self.rec, self.rec_i = None, 0
        self.man = None
        self.demo = None
        if self._demo_stop:                                      # demo interrupted during its own E-STOP
            self._demo_stop = False
            self.btn_estop.setChecked(False)
        self.sl_emg.setValue(0)
        self.chk_emg.setChecked(False)
        self.statusBar().showMessage(T("ready"))                 # an active E-STOP stays active until the user releases it

    def _start(self) -> None:
        i = self.cmb_src.currentIndex()
        if i == 0:
            path = self.cmb_rec.currentData()
            if not path:
                self.statusBar().showMessage(T("nofile"))
                return
            rec = load_recording(path)
            if rec is None:
                self.statusBar().showMessage(T("badcsv"))
                return
            self._reset()
            self.rec, self.rec_i = rec, 0
            self.eng.reset(rec.fs)
            self.eeg = deque(maxlen=int(EEG_SHOW_S * rec.fs))
            self.statusBar().showMessage(T("replaying", n=rec.name, fs=rec.fs, d=rec.duration_s))
        elif i == 1:
            self._reset()
            self.statusBar().showMessage(T("manual_hint") if self._control() != "EMG" else T("slider_hint"))
        else:
            self._reset()
            if not self.link_ready:
                if self.stack.currentWidget() is self.gui_page:
                    self.tabs.setCurrentIndex(2)
                self.statusBar().showMessage(T("no_board_start") if self.link is None else self._board_text[1])
                return
            self._hold_board(False)
            self.eeg_in.clear()
            self.emg_in.clear()
            self._t_emg = time.monotonic()
            self.eng.reset(BoardLink.FS)
            self.eeg = deque(maxlen=int(EEG_SHOW_S * self.eng.fs))
            d = self.link.identity
            self._board_label = f"{self.board_name()} on {self.link.port}" + ("" if not d else ", built-in test signal" if d["test"] else ", sensor")
            self._emg_real = self.board_signal() in ("EMG", "BOTH") and not d.get("test", True)
            self.statusBar().showMessage(T("b_live"))
            self._match_board()
            self._adapt()
        self.running = True

    def _pause(self) -> None:
        if self.running or self.paused:
            self.running, self.paused = self.paused, self.running

    def _hold_board(self, on: bool) -> None:
        """Stop and Reset also open the hand of a connected board and keep its motors off until the next Start."""
        if on == self._board_stopped or self.link is None or not self.link_ready:
            return
        self._board_stopped, self._estop_t = on, time.monotonic()
        if on or not self.btn_estop.isChecked():
            self.link.send("estop" if on else "run")

    def _stop(self, text: str = "") -> None:
        """Normal end of a run: it is stored, the plots stay, the hand opens."""
        if not (self.running or self.paused):
            return
        self._store_run()
        self._stored = self.stopped = True
        self.running = self.paused = False
        self.man = self.demo = None
        if self._demo_stop:
            self._demo_stop = False
            self.btn_estop.setChecked(False)
        self._hold_board(True)
        self.sl_emg.setValue(0)
        if self.eng.sim.emg_measured is not None:
            self.eng.sim.emg_connected, self.eng.sim.emg_measured = True, (0.0, 0.0)
        self.eng.pending.clear()
        self._opening = 10.0
        self._console_add("run stopped")
        self.statusBar().showMessage(text or T("stopped"))

    def _reset_click(self) -> None:
        self._hold_board(True)
        self._reset()

    def _sync_run_buttons(self) -> None:
        on = self.running or self.paused
        self.btn_pause.setText(T("resume") if self.paused else T("pause"))
        for b in (self.btn_pause, self.btn_stop, self.present.b_pause, self.present.b_stop):
            b.setEnabled(on)
        self.present.b_pause.setText(self.btn_pause.text())

    def _manual(self, state, lost: bool = False) -> None:
        if self.cmb_src.currentIndex() != 1:
            return
        if self.stopped:
            self._reset()
        self.running, self.paused = True, False
        self.man = (state, lost)          # re-sent every second, like the real estimator (else the watchdog opens the hand)
        self._man_t = self.eng.t
        self.eng.manual(state, lost)

    # ------------------------------------------------------------------ main tick
    def _condition(self) -> str:
        c = [TXT["en"][self._fault]] if self._fault != "f_none" else []
        if not self.chk_obj.isChecked():
            c.append("No object")
        return ", ".join(c) or "normal"

    def _log(self, e: Engine) -> None:
        self._seen[(e.control, self._condition())] = True
        h = self.hist
        for k, v in (("t", e.t), ("q", e.closure), ("ref", e.reference), ("F", e.grip), ("R", e.rod_force), ("U", e.emg_u),
                     ("st", float("nan") if e.last is None or e.last.state is None else float(e.last.state))):
            h[k].append(v)
            self.full[k].append(v)
        pl = e.sim.plant
        for k, v in (("N", pl.tip_force.copy()), ("P", pl.rod_force.copy()), ("S", pl.s.copy()), ("V", np.array(e.sim.V, float)), ("mode", e.mode),
                     ("state", STATE_NAMES.get(e.last.state if e.last is not None else None, "-"))):
            self.full[k].append(v)
        while h["t"] and h["t"][0] < e.t - SET["hist"]:
            for d in h.values():
                d.popleft()

    def _tick(self) -> None:
        self._tune_step()
        if self.body is not None and not self.body.tick():
            self.stop_body()
        self._show_pill()
        e = self.eng
        if self.running:
            speed = 1.0
            src = self.cmb_src.currentIndex()
            if src == 0 and self.rec is not None:
                speed = float(self.cmb_speed.currentText().rstrip("x"))
                self._acc += self.rec.fs * TICK_MS / 1000.0 * speed
                n = int(self._acc)
                self._acc -= n
                chunk = self.rec.volts[self.rec_i:self.rec_i + n]
                self.rec_i += n
                if chunk.size:
                    e.feed(chunk)
                    self.eeg.extend(chunk)
                    self.eeg_full.extend(chunk)
                if self.rec_i >= self.rec.n and not e.sim.sup.estop:
                    self._stop(T("rec_done"))
            elif src == 1 and getattr(self, "man", None) and e.t - self._man_t >= 1.0:
                self._man_t = e.t
                e.manual(*self.man)
            elif src == 2:
                chunk = [self.eeg_in.popleft() for _ in range(len(self.eeg_in))]
                if chunk:
                    e.feed(chunk)
                    self.eeg.extend(chunk)
                    self.eeg_full.extend(chunk)
                if self.board_signal() in ("EMG", "BOTH"):
                    if self.emg_in:
                        _, mv, u = self.emg_in[-1]
                        if self.link.identity.get("case") == 0 and HAND["max_mv"] > HAND["rest_mv"] + 60 and not self.link.identity.get("test"):
                            u = min(max((mv - HAND["rest_mv"]) / (HAND["max_mv"] - HAND["rest_mv"]), 0.0), 1.2)
                        self.emg_in.clear()
                        self._t_emg, e.sim.emg_connected, e.sim.emg_measured = time.monotonic(), True, (mv / 1000.0, u)
                        self.lbl_emg.setText(T("b_emg", v=f"{mv:.0f}"))
                    elif time.monotonic() - self._t_emg > 0.5:       # no new value: the watchdog opens the hand
                        e.sim.emg_connected = False
                elif self.link is None and e.sim.emg_measured is not None:
                    e.sim.emg_connected = False
                if self.link is not None and self.chk_pc.isChecked() and e.last is not None and e.last.state is not None and not e.last.signal_lost and e.last is not getattr(self, "_sent", None):
                    self._sent = e.last
                    self.link.send(f"state {e.last.state}")
            self._demo_step()
            if self.running:
                e.advance(TICK_MS / 1000.0 * speed, self._log)
        elif self._opening > 0:                                  # after Stop: open the hand, not a part of the stored run
            self._opening = self._opening - TICK_MS / 1000.0 if e.closing > 0.5 else 0.0
            e.drive = True
            if e.last is None or e.last.state != 0 or e.t - e.last.t >= 1.0:
                e.manual(0)
            e.advance(TICK_MS / 1000.0, lambda _: None)
        self._update_values()
        self.tick_n += 1
        pres = self.stack.currentWidget() is self.present
        if self.tick_n % 2 == 0 and (pres or self.stack.currentWidget() is self.gui_page and self.tabs.currentIndex() == 0):
            x, f = e.fingers()
            (self.present.view if pres else self.view).set_pose(x, f, e.params.N_limit, e.sim.plant.object_present)
        if self.tick_n % PLOT_EVERY == 0:
            if pres:
                self.present.update_plots()
                return
            self._update_board()
            if self.tabs.currentIndex() == 1:
                self._update_actuators()
            else:
                self._update_plots()

    def _update_values(self) -> None:
        e = self.eng
        d = e.last
        st = d.state if d is not None else None
        name = STATE_NAMES.get(st, "-")
        self.badge.set_state(name, "#b91c1c" if e.mode in ("E-STOP", "SENSOR-FAULT", "SIGNAL-LOST", "WATCHDOG") else
                             ("#0d9488" if e.mode.startswith("GRASP") else "#6b7280") if e.control == "EMG" else STATE_COLORS.get(st, "#6b7280"),
                             e.mode, e.emg_u if e.control == "EMG" else None)
        pr = d.proba if d is not None else {}
        vals = {
            "source": self.cmb_src.currentText() if self.cmb_src.currentIndex() != 2 or self.link is None else L(self.board_name()), "sampling rate fs [Hz]": f"{e.fs:.1f}",
            "window quality": L(d.quality) if d is not None else "-",
            "probability Relaxed": f"{pr.get(0, float('nan')):.2f}" if pr else "-",
            "probability Focused": f"{pr.get(1, float('nan')):.2f}" if pr else "-",
            "probability Sleepy": f"{pr.get(2, float('nan')):.2f}" if pr else "-",
            "confidence": f"{d.confidence:.2f}" if d is not None else "-", "supervisor mode": L(e.mode),
            "control signal": e.control, "EMG command [0-1]": f"{e.emg_u:.2f}" if e.control != "EEG" else "-",
            "reference closure [%]": f"{min(100.0, max(0.0, e.reference)):.0f}", "closure [%]": f"{e.closing:.0f}",
            "pressure [% of limit]": f"{e.pressure:.0f}", "grip force [N]": f"{e.grip:.2f}",
            "actuator force [N]": f"{e.rod_force:.1f}", "sim time [s]": f"{e.t:.1f}",
        }
        f = e.last_feats or {}
        for n in (FEATURE_NAMES if SET["feats"] else []):
            vals[f"feat: {n}"] = f"{f[n]:.3f}" if n in f else "-"
        for i, r in enumerate(self.rows):
            self.table.item(i, 1).setText(vals[r])
        qual = d.quality if d is not None else "-"
        for bq, bp in ((self.bar_q, self.bar_p), (self.present.bar_q, self.present.bar_p)):
            bq.set(e.closing / 100.0, f"{T('gauge_q')}  \u200e{e.closing:.0f}\u00a0%", (T("touched") if e.sim.plant.object_present else T("closed_empty")) if e.closing >= 99.5 else "", e.cp["color"])
            bp.set(e.pressure / 100.0, f"{T('gauge_p')}  \u200e{e.pressure:.0f}\u00a0%", f"\u200e{e.grip:.1f}\u00a0N\u200e", force_color(e.pressure / 100.0))
        self.present.set_state(self.badge)
        emg_txt = T("emg_bad") if e.sim.emg_lost else T("emg_ok")
        eeg_txt = f"{T('quality')}: {L(qual)}"
        bad = (e.control != "EEG" and e.sim.emg_lost) or (e.control != "EMG" and qual not in ("ok", "-"))
        self.lbl_q.setText({"EEG": eeg_txt, "EMG": emg_txt}.get(e.control, f"EEG: {L(qual)}   |   {emg_txt}"))
        self.lbl_q.setStyleSheet(f"background:{'#dc2626' if bad else '#6b7280' if e.control == 'EEG' and qual == '-' else '#16a34a'}; color:white; font-weight:700; padding:4px; border-radius:4px;")
        self._sync_run_buttons()
        cur = (name, e.mode, qual)
        if self.stopped:                                         # the hand opens after the run: no events
            self._prev = cur
        if cur != self._prev:
            if cur[0] != self._prev[0] and e.control != "EMG":
                self._console_add(f"EEG state: {cur[0]}")
            if cur[1] != self._prev[1]:
                self._console_add(f"supervisor mode: {cur[1]}")
            if cur[2] != self._prev[2] and qual not in ("-",):
                self._console_add(f"window quality: {qual}")
            self._prev = cur

    def _update_plots(self) -> None:
        e, h = self.eng, self.hist
        if self.eeg and self.lE.get_visible():
            y = np.fromiter(self.eeg, float)
            x = np.arange(y.size) / e.fs
            self.lE.set_data(x, y)
            self.axE.set_xlim(0, max(EEG_SHOW_S, x[-1]))
            lo, hi = float(y.min()), float(y.max())
            pad = max(0.02, 0.1 * (hi - lo))
            self.axE.set_ylim(lo - pad, hi + pad)
        else:
            self.lE.set_data([], [])
            if self.lE.get_visible():
                self.axE.set_xlim(0, EEG_SHOW_S)
                self.axE.set_ylim(1.5, 1.8)
        if h["t"]:
            t = np.fromiter(h["t"], float)
            self.lU.set_data(t, np.fromiter(h["U"], float))
            self.lS.set_data(t, np.fromiter(h["st"], float))
            self.lT.set_data(t, np.clip(np.fromiter(h["ref"], float), 0, 100))
            self.lQ.set_data(t, np.clip(np.fromiter(h["q"], float), 0, 100))
            self.lF.set_data(t, np.fromiter(h["F"], float))
        end = max(SET["hist"], h["t"][-1] if h["t"] else 0.0)
        for a in (self.axU, self.axQ, self.axF) + ((self.axE,) if self.lS.get_visible() else ()):
            a.set_xlim(end - SET["hist"], end)
        self.axQ.set_ylim(-0.05 * CLOSURE_MAX, CLOSURE_MAX)
        self.axF.set_ylim(-0.03 * e.cp["fax"], e.cp["fax"])
        self.canvas.draw_idle()

    def closeEvent(self, ev) -> None:  # noqa: N802
        self._store_run()
        self.scan_timer.stop()
        self.watch.stop_ev.set()
        self.disconnect_board()
        ev.accept()


def _install_crash_logging() -> None:
    """Show Python errors in a dialog (instead of silently closing the program) and log them; also log native crashes."""
    import traceback, faulthandler
    log = DATA_DIR / "error_log.txt"
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        faulthandler.enable(open(DATA_DIR / "crash_log.txt", "a"))
    except Exception:
        pass

    def hook(et, ev, tb):
        txt = "".join(traceback.format_exception(et, ev, tb))
        try:
            with open(log, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + txt + "\n")
        except Exception:
            pass
        try:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(None, "Error", "An error occurred. The program keeps running.\n\n" + txt[-1500:] + "\nLog file: " + str(log))
        except Exception:
            pass
    sys.excepthook = hook


def self_test(app, w, out: Path) -> int:
    """Operate the real window without a user: both demos, one recording, E-STOP, presentation mode, all exports.
    Writes result.txt (and the exported files) to `out`. Returns 0 if every step worked."""
    import traceback
    out.mkdir(parents=True, exist_ok=True)
    lines, code = [], 0

    def play(seconds: float) -> None:
        for _ in range(int(seconds * 1000 / TICK_MS)):
            w._tick()
            app.processEvents()

    try:
        w.timer.stop()
        for case in (1, 2):
            w._go_demo(case)
            play(12)
            lines.append(f"case {case} demo: closure {w.eng.closing:.0f} %, pressure {w.eng.pressure:.0f} %, mode {w.eng.mode}")
            if w.eng.closing < 100:
                raise RuntimeError("the hand did not reach the object")
            w.grab().save(str(out / f"case{case}.png"))
            w._stop()
            play(8)
            if w.running or w.eng.closing > 5 or w.btn_estop.isChecked():
                raise RuntimeError("Stop did not end the run and open the hand")
            w._export_all(out / f"case{case}")
        lines.append(f"stop: run ended, hand open; exports go to {export_folder()}")
        w._toggle_present()
        play(1)
        w.grab().save(str(out / "presentation.png"))
        w._toggle_present()
        w._set_estop(True)
        play(2)
        lines.append(f"E-STOP: mode {w.eng.mode}, force {w.eng.pressure:.0f} %")
        if w.eng.mode != "E-STOP" or w.eng.pressure > 0:
            raise RuntimeError("the E-STOP did not open the hand")
        w._set_estop(False)
        w._go_gui(1)
        w.cmb_ctl.setCurrentIndex(SOURCES.index("EEG"))
        w.cmb_src.setCurrentIndex(0)
        w._start()
        play(8)
        lines.append(f"recording: {w.eng.t:.1f} s replayed, EEG state {w.full['state'][-1]}")
        import esptool
        import serial
        from eegbio.boards import FIRMWARE_DIR
        ext = lambda b: "bin" if b.startswith("esp") else "uf2" if b.startswith("pico") else "hex"      # noqa: E731
        files = sorted({FIRMWARE_DIR / FIRMWARE_OF[b] / f"{program_of(b, c, q)}.{ext(b)}" for b in FIRMWARE_OF for c in (1, 2) for q in SOURCES})
        files += [sketch_of(b, c, q) for b in BOARDS for c in (1, 2) for q in SOURCES]
        lost = [str(f) for f in files if not f.exists()]
        if lost:
            raise RuntimeError("board files not found: " + ", ".join(lost))
        esptool.loader.StubFlasher("esp32")          # data file of esptool, needed for the ESP32
        lines.append(f"boards: {len(files)} program files, esptool {esptool.__version__}, pyserial {serial.__version__}, connected now: {[p for p, _, _ in find_boards()]}")
        lines.append(f"results: {len(w.res)} of {len(FIGURES)} figures")
        w.toggle_chat()
        for said, want in (("open case 2", "case2"), ("زود السرعة", "faster"), ("what is the weather", "unknown")):
            got = w.nabd.understand(said)[0]
            if got != want:
                raise RuntimeError(f"assistant: {said!r} -> {got}")
        w.chat.ask("stop")
        w.toggle_chat()
        rest, hold = [160 + 8 * (i % 3) for i in range(250)], [1500 + 60 * (i % 5) for i in range(250)]
        lines.append(f"assistant: {len(assistant.INTENTS)} topics; AI settings: {w.ai.settings(rest, hold)}")
        missing = [n for n in [f"case{c}/{f}" for c in (1, 2) for f in ("Run_Report.pdf", "Run_Report.xlsx", "Run_Data.csv", "Run_Report.png")] + ["presentation.png"] if not (out / n).is_file()]
        if missing:
            raise RuntimeError("files not written: " + ", ".join(missing))
        lines.append("SELF-TEST PASSED")
    except Exception:
        lines += [traceback.format_exc(), "SELF-TEST FAILED"]
        code = 1
    (out / "result.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return code


def main() -> None:
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    load_settings()
    _install_crash_logging()
    app.setStyle("Fusion")
    apply_theme(app)
    w = MainWindow()
    w.show()
    if "--self-test" in sys.argv[1:]:                   # used after the .exe was built: Application.exe --self-test FOLDER
        rest = sys.argv[sys.argv.index("--self-test") + 1:]
        code = self_test(app, w, Path(rest[0] if rest else "self_test"))
        w.close()
        sys.exit(code)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
