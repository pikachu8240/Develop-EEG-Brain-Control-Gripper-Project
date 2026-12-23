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
  - Welcome page with the university and faculty logos, then two buttons:
    Case 1 (hand exoskeleton) and Case 2 (prosthetic hand).
  - Three control modes: EEG, EMG (simulated, muscle slider) or EEG + EMG.
  - Demo mode runs a complete grasp scenario without any hardware.
  - Replay mode runs the real recorded EEG files that are packed inside.
  - Export buttons write CSV, Excel and a one-page PDF report to
    Documents\EEG_Hand_System\exports.
  - E-STOP button, "signal lost" and "electrode off" switches, PID sliders, language (English / Arabic), theme and font size.

The program is a simulation tool. It is not a medical device.

Run from source instead (needs Python 3.10 or newer)
-----------------------------------------------------
  cd 08_GUI
  pip install -r software\requirements.txt
  python start_application.py

Build the .exe yourself
-----------------------
  See 08_GUI\exe_build_kit\README_BUILD.txt  (or push a tag such as v4.0.0 and
  GitHub builds it automatically, see .github\workflows\build-windows-exe.yml).
