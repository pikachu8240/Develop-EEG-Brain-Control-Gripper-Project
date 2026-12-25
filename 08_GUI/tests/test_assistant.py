"""The assistant "Nabd", the AI settings and the settings of the hand."""
import os
import sys

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "software"), os.path.join(HERE, "..")]
pytest.importorskip("PyQt5")

import start_application as A  # noqa: E402
from eegbio import assistant, tuning  # noqa: E402
from test_gui import app, run, win  # noqa: E402,F401

SENTENCES = [("open case 2", "case2"), ("خش على الكيس الأولى", "case1"), ("معايا ESP32", "esp32"), ("arduino nano", "nano"), ("اردوينو اونو", "uno"), ("زود السرعة", "faster"), ("make it slower please", "slower"),
             ("خلي السرعة 60", "speed"), ("وقف دلوقتي", "stop"), ("ابدأ التجربة", "start"), ("طلعلي تقرير", "pdf"), ("explain eeg please", "how_eeg"), ("ظبطلي الاعدادات", "tune"),
             ("البوردة مش بتتقري", "not_found"), ("what is the weather", "unknown"), ("who is the president", "unknown")]


@pytest.mark.parametrize("said,want", SENTENCES)
def test_assistant_understands(said, want):
    assert assistant.Assistant().understand(said)[0] == want


def test_every_answer_and_button_exists():
    for name, (_, en, ar, buttons) in assistant.INTENTS.items():
        assert en and ar, name
        assert all(b in assistant.BUTTONS for b in buttons), name


def test_assistant_does_what_it_says(win, monkeypatch):              # noqa: F811
    monkeypatch.setattr(A, "HAND", dict(A.HAND_DEFAULT))
    win.toggle_chat()
    win.chat.ask("open case 2")
    assert win.case == 2 and win.stack.currentWidget() is win.gui_page
    win.chat.ask("زود السرعة")
    assert A.HAND["speed"] == 115 and win.eng.params.v_ref[0] > win.eng.cp["params"]().v_ref[0]
    win.chat.ask("set the force to 40")
    assert A.HAND["force"] == 40 and win.sl_lim.value() == 40
    win.chat.ask("start")
    assert win.running
    run(win, 1)
    win.chat.ask("stop")
    assert not win.running
    win.chat.ask("asdf qwerty")
    assert win.chat.history[-1][1].startswith("I do not know")
    win.chat.ask("معايا ESP32")
    assert win.board_kind == "esp32" and win.tabs.currentIndex() == 2


def test_ai_settings_of_a_weak_muscle():
    ai, rng = tuning.AutoSettings(), np.random.default_rng(1)
    assert ai.quality["err_model"] < 0.9 * ai.quality["err_default"]
    rest = 160 + 10 * np.abs(rng.standard_normal(250))
    got = ai.settings(rest, 600 + 60 * rng.standard_normal(250))
    assert 6 <= got["on"] <= 55 and got["off"] < got["on"] and 150 <= got["hold"] <= 500
    with pytest.raises(ValueError):
        ai.settings(rest, rest)


def test_ai_tunes_from_the_screen(win, monkeypatch):                 # noqa: F811
    monkeypatch.setattr(A, "HAND", dict(A.HAND_DEFAULT))
    win._go_gui(1)
    win.cmb_ctl.setCurrentIndex(A.SOURCES.index("EMG"))
    win.start_tune()
    for _ in range(int(10.5 * 1000 / A.TICK_MS)):
        win._tick()
    assert win.tune is None and win.lbl_tune.text().startswith("Done")
    assert win.eng.sim.emg.ON == A.HAND["on"] / 100
