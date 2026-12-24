"""Build the stand-alone Windows program. Nothing has to be installed on the computer that uses it.

Run inside the folder 08_GUI:
    pip install -r software\\requirements.txt pyinstaller
    python build\\build_exe.py             one single file:  08_GUI\\build\\dist\\Application.exe
    python build\\build_exe.py --folder    a folder with the program and its libraries, starts faster
"""
import os
import sys
from pathlib import Path

import PyInstaller.__main__ as pyinstaller

HERE = Path(__file__).resolve().parent
GUI = HERE.parent
ROOT = GUI.parent
ONEFILE = "--folder" not in sys.argv

DATA = [(GUI / "software", "software"), (GUI / "cad_frames", "cad_frames"), (GUI / "icons", "icons"),
        (ROOT / "09_Data", "09_Data"), (ROOT / "11_Results", "11_Results")]
DATA += [(p, f"Codes/{p.relative_to(ROOT / 'Codes').parent.as_posix()}") for p in sorted((ROOT / "Codes").rglob("*.ino"))]
UNUSED = ["tkinter", "IPython", "notebook", "scipy", "sklearn", "pandas", "joblib", "pytest", "eegbio.training",
          "PyQt5.QtWebEngineWidgets", "PyQt5.QtQml", "PyQt5.QtQuick", "PyQt5.QtMultimedia", "PyQt5.QtBluetooth", "PyQt5.QtSql"]

args = ["--noconfirm", "--clean", "--windowed", "--onefile" if ONEFILE else "--onedir", "--name", "Application",
        "--distpath", str(HERE / "dist"), "--workpath", str(HERE / "temp"), "--specpath", str(HERE / "temp"), "--paths", str(GUI / "software"),
        "--collect-submodules", "eegbio", "--collect-all", "esptool", "--collect-submodules", "serial", "--hidden-import", "openpyxl"]
for name in UNUSED:
    args += ["--exclude-module", name]
for src, dst in DATA:
    args += ["--add-data", f"{src}{os.pathsep}{dst}"]
if sys.platform.startswith("win"):
    args += ["--icon", str(GUI / "icons" / "app_icon.ico")]
pyinstaller.run([*args, str(GUI / "start_application.py")])
print("Done:", HERE / "dist" / ("Application.exe" if ONEFILE else "Application"))
