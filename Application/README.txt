APPLICATION  -  EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand
===========================================================================

Application.exe is the complete program as ONE file. Double-click it.
Nothing else has to be installed (no Python, no libraries). Windows 64 bit.

How to get it
-------------
The program is about 134 MB, which is too large to keep inside the repository,
so it is published on the "Releases" page of the GitHub repository:

  1. Open the repository on GitHub and click "Releases" (right side of the page).
  2. Open the newest release and download  Application.exe  under "Assets".
  3. Double-click it. The first start takes 10 to 30 seconds because the program
     unpacks itself; later starts are quicker.

If Windows shows "Windows protected your PC" (SmartScreen): the file is not
digitally signed, because a signing certificate costs money. Click "More info",
then "Run anyway".

What it does
------------
  - Start page with one card for each device: picture, last session, Start, Demo.
  - 3D hand: drag to turn, wheel to zoom. The finger colour shows the force.
  - Closure 100 % = the fingers touch the object; pressure = force in % of the limit.
  - Presentation mode (F11): full screen with large text.
  - Three control modes: EEG, EMG (simulated, muscle slider) or EEG + EMG.
  - Demo mode runs a complete grasp scenario without any hardware.
  - Replay mode runs the real recorded EEG files that are packed inside.
  - Export writes a PDF run report (results, PASS/FAIL checks, signals, sign-off),
    Excel, CSV and PNG to  Documents\EEG_Hand_System\exports.
  - Page Actuators shows every motor, page Runs compares finished runs.
  - Page ESP32 shows the status of the board and calibrates it (serial port).
  - E-STOP (Esc) on every page, signal lost, electrode off, broken force wire, stuck position
    sensor and weak battery; PID and force-limit sliders; English / Arabic,
    light / dark theme and font size.
  - Keys: F5 start, F6 pause, F7 demo, F11 presentation, Esc E-STOP, Ctrl+P report.

The program is a simulation tool. It is not a medical device.

Run from source instead (needs Python 3.10 or newer)
-----------------------------------------------------
  cd 08_GUI
  pip install -r software\requirements.txt
  python start_application.py

Build the .exe yourself
-----------------------
  See 08_GUI\exe_build_kit\README_BUILD.txt  (or push a tag such as v6.0.0 and
  GitHub builds it automatically, see .github\workflows\build-windows-exe.yml).
