# Boards guide

> Back to the [project README](../README.md) or the [index](00_INDEX.md).

The same guide with drawings: [Boards_Guide.pdf](../01_Hardware/Arduino_Boards/PDF/Boards_Guide.pdf).

> Tested with emulators of the ESP32, Uno, Nano and Mega, **not with real boards**. Do the first test on a real board without a person and with the motor supply off.

## Which board

| Board | Case 1 (3 motors) | Case 2 (5 motors and a servo) |
|---|---|---|
| ESP32 DevKit | Signal and motors | Signal and motors |
| Arduino Mega 2560 | Signal and motors | Signal and motors |
| Arduino Uno, Nano | Signal and motors | Signal only |
| Leonardo, Micro, Uno R4, Pico, STM32, ESP8266, Teensy and others | Signal only | Signal only |

## Version 10: what happens by itself

The application carries the programs for ESP32, ESP32-S2, S3, C3, ESP8266, Arduino Uno, Nano, Mega 2560, Leonardo, Micro, Raspberry Pi Pico and Pico 2. A board without a program, or with another case or signal than the one chosen, gets the right program by itself (once per plug; switch "Install the code by itself"). Motor control: ESP32 and Mega (both cases), Uno and Nano (Case 1); the other boards send the signal only. If an ESP32 does not start the installation, hold its BOOT button while it begins. Tested with emulators only, never with a physical board.

## Plug in and start

1. Open the application and connect the board with its USB cable. Use a cable with data lines.
2. The application finds the port, asks the board for its case and signal, and starts the run within about two seconds.
3. Until the sensor is switched on, the board sends a test signal, marked TEST. The motors stay off.

**Your own signal:** press **Try it on my body** (start page or the panel *Run*), choose the case and EMG or EEG, and plug the board. The application switches the board to the sensor, calibrates the muscle (relax, then contract) and moves the 3D hand live. Run the laptop on battery while electrodes are on the skin.
4. Pull the cable out at any time. The hand opens after 2.5 s without data.

If no port appears, install the driver of the USB chip on the board: CH340 (WCH) or CP2102 (Silicon Labs).

## Install or update the program of a board

1. Open the page **Boards** and press **Install**.
2. Check the port and the type of the board, and choose the device and the signal.
3. Wait 5 to 30 seconds. The run starts by itself.

## Change the program

| Folder | ESP32 | Arduino Uno, Nano, Mega 2560 |
|---|---|---|
| `Codes/Case1_Hand_Exoskeleton/EEG` | `Case1_EEG_ESP32.ino` | `Case1_EEG_Arduino.ino` |
| `Codes/Case1_Hand_Exoskeleton/EMG` | `Case1_EMG_ESP32.ino` | `Case1_EMG_Arduino.ino` |
| `Codes/Case2_Prosthetic_Hand/EEG` | `Case2_EEG_ESP32.ino` | `Case2_EEG_Arduino.ino` |
| `Codes/Case2_Prosthetic_Hand/EMG` | `Case2_EMG_ESP32.ino` | `Case2_EMG_Arduino.ino` |
| `Codes/Other_Boards/Any_Board_Signals` | `Any_Board_Signals.ino` for every other board | |

1. Open the file in the Arduino IDE. The strokes, the force limit, the PID gains and the pins are at the top.
2. Choose the board and the port, and press **Upload**.
3. The EEG programs for the ESP32 need the library *Adafruit ADS1X15*.
4. To let the application install your changed program, export the compiled file and replace the one in `08_GUI/software/firmware`.

## First start with motors

1. Motor supply off: connect the USB cable and check that the E-STOP button changes the mode in the application.
2. Motor supply on: move every motor with short steps (`jog 1 4 300`) to the open position and press **Save open position**, then do the same for the closed position.
3. Press on a fingertip with a known force and send `cal force 1 5` (finger 1, 5 N).
4. For EMG, press **Calibrate EMG**: rest for 5 s, then contract as strongly as possible for 3 s.
5. Press **Run**. Before this calibration the motors do not move.

## Messages at 115200 baud

| Line | Meaning |
|---|---|
| `#ID,MEGA2560,2,EMG,2.0,SENSOR` | Board, case, signal, version, SENSOR or TEST |
| `12004000,13268` | EEG: time in µs and value of the converter, 250 lines per second |
| `#E,940,0.43` | EMG: envelope in mV and command from 0 to 1, 50 lines per second |
| `#S,...` | Status, 5 times per second |

| Command | Effect |
|---|---|
| `id` | The board says who it is |
| `test on`, `test off`, `test auto` | Test signal always, never, or automatic (case programs: until the muscle is calibrated) |
| `estop`, `run` | Open and stop; start again |
| `cal open`, `cal close`, `cal force 2 1.0`, `cal emg` | Calibration |
| `jog 1 4 200` | Move motor 1 with 4 V for 200 ms |
| `help` | List of all commands |
