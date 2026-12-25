APPLICATION  -  EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand
===========================================================================
Benha University, Faculty of Engineering, Biomechatronics (MAM 433)
Ahmed Essam Yahia Hallawa          Supervisor: Dr. Muhammed Gaafar

Application.exe is the complete program in ONE file (Windows 64 bit, 90 MB).
Double-click it. Nothing has to be installed: no Python, no libraries,
no internet connection.

The first start takes 10 to 30 seconds, because the program unpacks itself.
If Windows shows "Windows protected your PC", click "More info", then
"Run anyway". The file is not digitally signed.

Share it
--------
Copy Application.exe to a USB stick, or send it as a document in WhatsApp.
The other person needs only this one file.

Connect a board
---------------
  1. Open the program and plug in the USB cable of the board.
  2. The program finds the board and starts the run by itself.
  3. Empty board: the program installs the right code on it by itself.
The sign at the top shows Connected (green) or Disconnected (red).
Motors: ESP32, Arduino Mega 2560 (both cases), Uno and Nano (Case 1).
Signal only: ESP32-S2, S3, C3, ESP8266, Leonardo, Micro, Pico, Pico 2.

New in Version 10
-----------------
  Boards page   sliders for speed and force, "AI: set it for me"
  Ask Nabd      offline assistant, Arabic and English
Without a sensor the board sends a test signal, and the motors stay off.
The boards were tested with emulators; no real board was tested yet.

Without a board
---------------
Press "Demo" or "Start" on the card of a device. The simulation uses the real
EEG recordings of the project and a simulated EMG signal.

Keys
----
  F5 start     F6 pause     F8 stop     F7 demo     F11 presentation
  Esc E-STOP   Ctrl+P PDF report

Exports
-------
PDF, Excel, CSV and image are written to
  the folder Exports beside Application.exe
The folder Example_Outputs shows one example for every case and signal.

self_test_result.txt is the result of the automatic check of this file on
Windows (both devices, recording, boards, results, E-STOP).

The program is a simulation and teaching tool. It is not a medical device.
