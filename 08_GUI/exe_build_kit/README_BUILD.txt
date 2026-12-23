Build the Windows program (Application.exe)

Option A: automatic, on GitHub (recommended)
  Push a version tag. GitHub builds the program on a Windows machine and attaches
  Application.exe to the Release of that tag:
      git tag v5.0.0
      git push origin v5.0.0
  (workflow: .github/workflows/build-windows-exe.yml)

Option B: by hand on Windows (about 5-10 minutes)
  1. Open Command Prompt inside the 08_GUI folder of the project.
     Use a folder path without Arabic letters (for example C:\eeg_build), because
     the Qt build tools fail on such paths.
  2. Run, one command per line:
       pip install -r software\requirements.txt
       pip install pyinstaller
       python build_exe.py
  3. Result: 08_GUI\dist\Application.exe   (one single file, about 134 MB)
     Send that one file. The other person needs nothing installed.
     For a faster-starting folder version run:  python build_exe.py --folder

Exports are written to Documents\EEG_Hand_System\exports.
