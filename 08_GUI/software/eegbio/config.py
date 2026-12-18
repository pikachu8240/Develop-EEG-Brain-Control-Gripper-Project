"""Central configuration (single source of truth for constants used across the project)."""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------- paths
import os
SOFTWARE_DIR = Path(os.environ.get("EEG_SOFTWARE_DIR") or Path(__file__).resolve().parents[1])   # env vars are set by the packaged .exe
PROJECT_DIR = Path(os.environ.get("EEG_PROJECT_DIR") or SOFTWARE_DIR.parent.parent)
RAW_DIR = PROJECT_DIR / "09_Data" / "raw_recordings"
PROCESSED_DIR = PROJECT_DIR / "09_Data" / "processed"
FIG_DIR = PROJECT_DIR / "11_Results" / "04_Data_and_Signals"
CLS_DIR = PROJECT_DIR / "11_Results" / "01_Classification"
PID_DIR = PROJECT_DIR / "11_Results" / "02_Control_PID"
SAFE_DIR = PROJECT_DIR / "11_Results" / "03_Safety"
RESULTS_DIR = PROJECT_DIR / "11_Results"
MODEL_DIR = SOFTWARE_DIR / "models"
MODEL_PATH = MODEL_DIR / "eeg_state_model.joblib"
SIM_DIR = PROJECT_DIR / "10_Mechatronics_Simulation"
VIDEO_DIR = PROJECT_DIR / "14_Videos"

# ---------------------------------------------------------------- EEG states
# Same integer coding as the original project so old code/CSV conventions keep working.
RELAXED, FOCUSED, SLEEPY = 0, 1, 2
STATE_NAMES = {RELAXED: "Relaxed", FOCUSED: "Focused", SLEEPY: "Sleepy"}
STATE_COLORS = {RELAXED: "#16a34a", FOCUSED: "#2563eb", SLEEPY: "#f59e0b"}

# ---------------------------------------------------------------- analysis windows
WINDOW_S = 3.0      # seconds per analysis window
HOP_S = 1.0         # seconds between windows

# EEG bands (Hz). Upper edge of beta is clipped to 0.9*Nyquist at run time.
BANDS = {
    "delta": (0.5, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 12.0),
    "beta": (13.0, 30.0),
}
MAINS_HZ = (50.0,)   # Egyptian mains; only the fundamental (the 25 Hz analogue low-pass removes most harmonics)

# ---------------------------------------------------------------- serial protocol (new firmware)
BAUD_RATE = 115200
