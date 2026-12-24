"""Arabic texts of the application (screen only; exported files are English)."""

AR = {
    # plots
    "EEG [V]": "إشارة EEG [فولت]", "EMG command": "أمر الـ EMG", "closure [%]": "الإغلاق [%]", "grip force [N]": "قوة القبضة [نيوتن]", "time [s]": "الزمن [ثانية]",
    "mental state": "الحالة الذهنية", "100 % = object touched": "100 % = لمس الجسم", "force limit = 100 % pressure": "حد القوة = 100 % ضغط", "reference": "المطلوب", "closure": "الإغلاق",
    "travel [mm]": "الحركة [مم]", "fingertip force [N]": "قوة طرف الصباع [نيوتن]", "voltage [V]": "الجهد [فولت]", "mean fingertip force [N]": "متوسط قوة الصوابع [نيوتن]",
    "Closure": "الإغلاق", "Fingertip force": "قوة طرف الصباع", "run": "تجربة",
    # actuators
    "A safety-supervised biomechatronic system: EEG acquisition, simulated EMG, state classification, control and musculoskeletal simulation":
        "منظومة ميكاترونكس حيوية بنظام أمان: قياس EEG، ومحاكاة EMG، وتصنيف الحالة، والتحكم، والمحاكاة العضلية الهيكلية",
    "Actuator": "الماتور", "Travel [mm]": "الحركة [mm]", "Goal [mm]": "الهدف [mm]", "Closure [%]": "الإغلاق [%]", "Fingertip [N]": "الصباع [N]", "Actuator [N]": "الماتور [N]",
    "Voltage [V]": "الجهد [V]", "Position [mm]": "المكان [مم]", "Force [N]": "القوة [نيوتن]",
    "index + little": "السبابة + الخنصر", "middle + ring": "الوسطى + البنصر", "thumb": "الإبهام", "index": "السبابة", "middle": "الوسطى", "ring": "البنصر", "little": "الخنصر",
    # runs
    "No.": "رقم", "Time": "الوقت", "Device": "الجهاز", "Signal": "الإشارة", "Condition": "الظروف", "Duration [s]": "المدة [ث]", "Grasps": "المسكات", "Time to contact [s]": "زمن اللمس [ث]",
    "Peak fingertip [N]": "أقصى قوة للصباع", "Peak actuator [N]": "أقصى قوة للماتور", "Longest release [s]": "أطول فتح [ث]", "normal": "عادي", "No object": "من غير جسم",
    "Hand exoskeleton": "هيكل خارجي", "Prosthetic hand": "يد صناعية",
    "No fault": "بدون عطل", "Force sensor wire broken": "سلك حساس القوة مقطوع", "Force sensor reads 20 % low": "حساس القوة بيقرا أقل 20 %", "Position sensor stuck": "حساس الحركة واقف",
    "Weak battery (9.6 V)": "بطارية ضعيفة (9.6 فولت)",
    # event console
    "EEG state": "حالة الـ EEG", "supervisor mode": "وضع الأمان", "window quality": "جودة الإشارة", "fault": "عطل", "object placed in the hand": "اتحط جسم في الإيد", "object removed": "اتشال الجسم",
    "E-STOP pressed on the board": "زرار الطوارئ اللي على البوردة اتداس", "board connected": "البوردة اتوصلت", "board disconnected": "البوردة اتفصلت",
    "ok": "سليمة", "flat": "مسطحة (القطب مفصول)", "rail": "برا المدى", "motion": "حركة", "Relaxed": "مسترخي", "Focused": "مركز", "Sleepy": "نعسان",
    "GRASP": "قبض", "GRASP-FORCE-LIMIT": "قبض (حد القوة)", "OPEN": "فتح", "DROWSY-RELEASE": "تحرير (نعاس)", "WATCHDOG": "مفيش بيانات", "SIGNAL-LOST": "الإشارة ضاعت", "SENSOR-FAULT": "عطل حساس",
    "E-STOP": "طوارئ", "init": "بداية", "SIGNAL-ONLY": "إشارات بس (من غير مواتير)", "TEST-SIGNAL": "إشارة اختبار (المواتير واقفة)", "NOT-CALIBRATED": "محتاج معايرة",
    # buttons and dialogs
    "Untick to watch the EEG decisions without moving the device": "شيل العلامة علشان تشوف قرارات الـ EEG من غير ما الجهاز يتحرك",
    "Reset gains to default": "رجوع للقيم الأصلية", "Save open position": "حفظ وضع الفتح", "Save closed position": "حفظ وضع القفل", "Calibrate EMG": "معايرة الـ EMG", "Run": "تشغيل", "Help": "مساعدة",
    "The board follows the classifier of the PC instead of its own classifier. It returns to its own after 2.5 s without a new state.":
        "البوردة بتمشي ورا المصنف اللي على الكمبيوتر بدل المصنف بتاعها، وبترجع لبتاعها بعد 2.5 ثانية من غير حالة جديدة.",
    "Operator": "اسم المشغل", "Subject code (no names)": "كود المستخدم (من غير أسماء)", "Reviewed by": "المراجع", "Notes": "ملاحظات", "University and faculty logos": "لوجو الجامعة والكلية",
    "Signals of the run": "إشارات التجربة", "Device views (CAD)": "صور الجهاز (CAD)", "Event log": "سجل الأحداث", "Signature fields": "مكان التوقيع", "Open EEG CSV": "فتح ملف EEG",
    # boards
    "Find by itself": "يعرفها لوحده", "Other board": "بوردة تانية", "Board": "البوردة", "Port": "المنفذ", "Case": "الحالة",
}
MODES = {k: AR[k] for k in ("GRASP", "GRASP-FORCE-LIMIT", "OPEN", "DROWSY-RELEASE", "WATCHDOG", "SIGNAL-LOST", "SENSOR-FAULT", "E-STOP", "init", "SIGNAL-ONLY", "TEST-SIGNAL", "NOT-CALIBRATED")}
