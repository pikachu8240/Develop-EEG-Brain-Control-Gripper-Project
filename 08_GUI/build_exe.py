"""Build a stand-alone program (no Python needed on the target computer).

Windows:   pip install -r software\\requirements.txt pyinstaller
           python build_exe.py            (one single file)
           python build_exe.py --folder   (a folder with the program and its libraries, starts faster)
Result:    dist\\Application.exe          (single file: double-click it, nothing else is needed)
           or dist\\Application\\Application.exe with --folder (send the whole folder)
"""
import os, sys
from pathlib import Path
import PyInstaller.__main__ as pyi

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; SEP = os.pathsep
data = [(HERE / "software", "software"), (HERE / "cad_frames", "cad_frames"), (HERE / "cad_frames_case2", "cad_frames_case2"),
        (HERE / "models3d", "models3d"),
        (HERE / "app_icon.png", "."), (ROOT / "09_Data", "09_Data"), (ROOT / "11_Results", "11_Results")]
ONEFILE = "--folder" not in sys.argv
args = ["--noconfirm", "--clean", "--windowed", "--onefile" if ONEFILE else "--onedir", "--name", "Application",
        "--distpath", str(HERE / "dist"), "--workpath", str(HERE / "build"), "--specpath", str(HERE), "--paths", str(HERE / "software"),
        "--collect-submodules", "sklearn", "--collect-submodules", "eegbio", "--hidden-import", "serial", "--hidden-import", "openpyxl",
        "--exclude-module", "tkinter", "--exclude-module", "IPython", "--exclude-module", "notebook"]
if (HERE / "app_icon.ico").exists() and sys.platform.startswith("win"): args += ["--icon", str(HERE / "app_icon.ico")]
for src, dst in data: args += ["--add-data", f"{src}{SEP}{dst}"]
args.append(str(HERE / "start_application.py"))
pyi.run(args)
print("Done:", HERE / "dist" / ("Application.exe" if ONEFILE else "Application"))
