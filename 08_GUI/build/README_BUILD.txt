Build the Windows program (Application.exe)

The finished program is already in the folder Application at the top of the project.
Build it again only after a change in 08_GUI.

  1. Install Python 3.12 or newer from python.org (tick "Add Python to PATH").
  2. Put the project in a folder path without Arabic letters (for example C:\eeg_build),
     because the Qt build tools fail on such paths.
  3. Open Command Prompt inside the folder 08_GUI and run, one command per line:
       python -m venv C:\eeg_build\venv
       C:\eeg_build\venv\Scripts\activate
       pip install -r software\requirements.txt pyinstaller
       python build\build_exe.py
  4. Result: 08_GUI\build\dist\Application.exe, one single file. Copy it to the folder Application.
     A folder version that starts faster:  python build\build_exe.py --folder

Check the new file (it operates every page and writes result.txt):
       Application.exe --self-test C:\eeg_build\check

Exports of the program are written to Documents\EEG_Hand_System\exports.
