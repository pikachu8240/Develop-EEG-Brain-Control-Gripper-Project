<div align="center">

# EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand

**A safety-supervised biomechatronic system: brain and muscle signals, one control chain, two hand devices**

Benha University · Faculty of Engineering · Department of Mechatronics Engineering · Biomechatronics (MAM 433)

![License](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.10%2B-green) ![MATLAB](https://img.shields.io/badge/MATLAB%2FOctave-scripts-orange) ![ESP32](https://img.shields.io/badge/ESP32-programs-red) ![Arduino](https://img.shields.io/badge/Arduino-Uno%20%C2%B7%20Nano%20%C2%B7%20Mega-00979D) ![OpenSim](https://img.shields.io/badge/OpenSim-models-purple) ![Status](https://img.shields.io/badge/status-academic%20prototype-lightgrey)

<a href="Images/01_Concept/project_idea.jpg"><img src="Images/01_Concept/project_idea.gif" alt="From a thought to a grip: EEG and EMG signals, front end, intent, safety and PID, hand exoskeleton (Case 1) and prosthetic hand (Case 2)" width="1000"></a>

<sub>Click the picture for the full-resolution version.</sub>

**[Download Application.exe](Application/Application.exe)** · **[Final project video](14_Videos/Final_Project/01_Final_Project.mp4)** · **[Technical report](12_Report/Technical_Report/Technical_Report.pdf)** · **[IEEE paper](12_Report/IEEE_Paper/IEEE_Paper.pdf)** · **[Presentation](13_Presentation)** · **[LinkedIn](https://www.linkedin.com/in/ahmedhallawa82)**

</div>

---

## Features

| | |
|---|---|
| **No code to write** | Plug in the USB cable: the application recognises the board (12 kinds), installs its program by itself and starts. A sign shows **Connected** (green) or **Disconnected** (red). |
| **Hand settings** | Sliders for speed, grip force, threshold and confirmation time; EEG, EMG or both together. |
| **AI settings** | 5 s rest and 5 s contraction: a small neural network sets the thresholds. Mean command error 12.6 % → 10.7 % on 1,000 *simulated* persons. |
| **Nabd, the assistant** | Arabic or English, offline, inside the program. |
| **Risk management** | Hazards, controls and tests against the [US and European requirements](Documentation_MD/RISK_MANAGEMENT.md). No certification is claimed. |

<p align="center"><img src="Images/11_Application/08_Boards.png" alt="A board connected: the program was installed by the application." width="860"></p>
<p align="center"><img src="Images/11_Application/24_AI_Settings.png" alt="Settings chosen by the AI model." width="49%"> <img src="Images/11_Application/23_Assistant_Nabd.png" alt="The assistant Nabd." width="49%"></p>

## Try it on your own body

One sensor on your forearm (or the EEG electrodes on your head), one board on USB, and the hand on the screen moves **with you, live**. Nothing is replayed from a recording.

1. Press **Try it on my body** on the start page.
2. Choose Case 1 or Case 2, and **EMG** or **EEG**.
3. Plug the board (ESP32 or Arduino). The program installs its code if needed and switches from the test signal to your sensor.
4. EMG: relax for 5 s, then contract for 5 s. Then close and open your hand: the signal and the 3D hand follow.

<p align="center"><img src="Images/11_Application/26_Body_Dialog.png" alt="Choosing the case and the sensor." width="44%"> <img src="Images/11_Application/28_Body_Live.png" alt="The live test: signal and 3D hand." width="54%"></p>

| Sensor | What the hand does | What it cannot do |
|---|---|---|
| EMG on the forearm | Closes when you contract, opens when you relax; a stronger contraction closes further | It does not copy single fingers |
| EEG on the head | Follows the detected state (focused: close) after a few seconds | It does not read hand movement |

> **Safety.** Run the laptop on its battery, charger unplugged, while electrodes are on the skin. Calibrated motors would move with you: keep the E-STOP at hand. This is not a medical device.
> **Status.** Tested with emulated boards. Not yet tested with a real sensor on a person.

## Inside the application: Nabd, the AI models and the icons

### The AI models

| Model | What it reads | What it decides | How good |
|---|---|---|---|
| EEG state: random forest, 300 trees | 13 numbers from 3 s of EEG | Relaxed, Focused or Sleepy | Trained on pseudo-labels of this project's recordings: not a clinical accuracy |
| EMG settings: neural network 8-32-32-3 | 5 s of rest and 5 s of contraction | Close threshold, open threshold, confirmation time | Mean command error 12.6 % → 10.7 % on 1,000 **simulated** persons (trained on 12,000) |
| Nabd: softmax regression on groups of letters | A typed sentence, Arabic or English | One of 47 topics or commands | 64 % on new sentences (cross-validation) |

`signal → filter → features → model or threshold → confirmation time → safety supervisor → motors`

* All three run on the computer, **without internet**.
* **Finding the board is not AI.** The program reads the USB identity of the chip and asks its boot program, so the answer is exact.
* No model can pass the force limit, the watchdog or the E-STOP. The confirmation time is never below 0.15 s.
* Code and training: [`states.py`](08_GUI/software/eegbio/states.py), [`tuning.py`](08_GUI/software/eegbio/tuning.py), [`assistant.py`](08_GUI/software/eegbio/assistant.py); the trained models are in [`08_GUI/software/models`](08_GUI/software/models).

### Nabd, the assistant

*Nabd* is Arabic for *pulse*. The button with the pulse line is on every page. Nabd leads a new user from the case to the board, obeys short commands (`faster`, `slower`, `stop`, `demo`, `export all`) and answers questions about the project, in Arabic or English. It only says texts written for this project: when it does not understand, it says so and shows buttons.

### One family of icons

<p align="center"><img src="Images/11_Application/25_Icons.png" alt="The icons of the application and their meaning." width="760"></p>

The icons are drawn by the program in one style, a white sign on a rounded tile, so they look the same on every computer and need no picture files or emoji.

| Choice | Reason |
|---|---|
| Teal | Main colour: exoskeleton, navigation, signals |
| Violet | Prosthetic hand, documents, automatic functions |
| Red | Danger only (E-STOP, warning) |
| Hand with cables / hand with joints | The two cases differ by shape, not only by colour |
| Pulse line | Nabd and the biosignals |
| EN / ع, sun / moon | Read at once, without words |

The application icon is a **gear** (the mechanics) with a **wave** inside (the signal of brain or muscle that drives it).

### Export of a run

After **Stop**, export from the panel *Export*, the page *Runs* or with `Ctrl+P`. Files go to the folder `Exports` beside the program, one folder per case, and an earlier export is never overwritten. If Windows protects that folder, they go to `EEG_Hand_System/Exports` in your user folder and the program says where.

| File | Content |
|---|---|
| `Run_Report.pdf` | Main numbers, plots and safety checks |
| `Run_Report.xlsx` | Samples and summary |
| `Run_Data.csv` | Time series for MATLAB or Python |
| `Run_Report.png` | One picture of the run |

## Contents

1. [The idea in one picture](#1-the-idea-in-one-picture)
2. [The problem and the two cases](#2-the-problem-and-the-two-cases)
3. [How the system works, step by step](#3-how-the-system-works-step-by-step)
4. [What is real and what is simulated](#4-what-is-real-and-what-is-simulated)
5. [Repository map](#5-repository-map)
6. [Hardware and EEG acquisition](#6-hardware-and-eeg-acquisition)
7. [Boards and programs](#7-boards-and-programs)
8. [Data audit and signal processing](#8-data-audit-and-signal-processing)
9. [State classification](#9-state-classification)
10. [EMG channel (simulated)](#10-emg-channel-simulated)
11. [Control and safety supervisor](#11-control-and-safety-supervisor)
12. [Case 1: hand exoskeleton](#12-case-1-hand-exoskeleton)
13. [Case 2: prosthetic hand](#13-case-2-prosthetic-hand)
14. [Mathematical model](#14-mathematical-model)
15. [MATLAB](#15-matlab)
16. [OpenSim musculoskeletal models](#16-opensim-musculoskeletal-models)
17. [The application](#17-the-application)
18. [Videos](#18-videos)
19. [Key results](#19-key-results)
20. [Getting started](#20-getting-started)
21. [Limitations](#21-limitations)
22. [Related work: does a project like this already exist?](#22-related-work-does-a-project-like-this-already-exist)
23. [References](#23-references)
24. [Authors and supervision](#24-authors-and-supervision)
25. [License](#25-license)

---

## 1. The idea in one picture

The picture above shows the whole project. Two electrodes on the forehead pick up the EEG, and a sensor on the forearm picks up the EMG of the muscles that close the fingers. The signals are amplified, digitised and turned into one command: close, hold or open. A safety supervisor checks every command, and a PID controller moves one of two devices: a **hand exoskeleton** for a weak hand (Case 1) or a **prosthetic hand** for a forearm amputation (Case 2).

*The header picture is an AI-generated concept illustration, not a photograph of a built device.*

<p align="center"><img src="11_Results/02_Control/01_block_diagram.png" alt="Control structure of both devices (blue: EEG, orange: EMG, red: safety, purple: control, green: device)." width="860"><br><sub><b>Fig. 2.</b> Control structure of both devices (blue: EEG, orange: EMG, red: safety, purple: control, green: device).</sub></p>

## 2. The problem and the two cases

Many people cannot use one hand: after a stroke the hand is often weak or stiff [[2]](Documentation_MD/REFERENCES.md#ref-2) [[3]](Documentation_MD/REFERENCES.md#ref-3), and after an amputation it is missing [[6]](Documentation_MD/REFERENCES.md#ref-6) [[7]](Documentation_MD/REFERENCES.md#ref-7). Assistive hands exist, but they are expensive or depend on a single signal. This project studies one low-cost control chain that listens to the brain and to the muscles, and applies it to both users.

| | **Case 1: hand exoskeleton** | **Case 2: prosthetic hand** |
|---|---|---|
| User | Has the hand but cannot close or open it reliably, for example after a stroke | Amputation through the forearm |
| Device | HERO, an open design printed on textile [[15]](Documentation_MD/REFERENCES.md#ref-15) [[16]](Documentation_MD/REFERENCES.md#ref-16) | Five-finger hand with a socket |
| Actuators | 3 linear screw actuators with Bowden cables, worn on the leg | 5 linear actuators in the palm and a servo that turns the thumb |
| EEG | One forehead channel (real recordings) | The same |
| EMG | Weak finger flexors of the forearm (simulated) | Residual finger flexors under the socket (simulated) |
| Force limit per fingertip | 3 N | 7 N |
| Close command to contact | 4.2 s | 0.6 s |
| What the simulation shows | Slow and gentle; helps a hand with moderate muscle tone | Fast; the thumb limits the grip |

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/01_worn_open.png" alt="Case 1: the HERO glove on a hand model, rendered from the CAD files (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="760"><br><sub><b>Fig. 3.</b> Case 1: the HERO glove on a hand model, rendered from the CAD files (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/02_grasp.png" alt="Case 2: the prosthetic hand holding a cylinder of 40 mm." width="760"><br><sub><b>Fig. 4.</b> Case 2: the prosthetic hand holding a cylinder of 40 mm.</sub></p>

### Why both signals work for both users

The muscles that close the fingers are **in the forearm, not in the hand**. A person with a weak hand still has them, and a person with an amputated hand usually keeps a part of them. Both can therefore give an EMG signal.

| | EEG | EMG |
|---|---|---|
| Needs muscle activity | No | Yes, from 25 to 30 % of the maximum contraction |
| Time to a decision | About 5 s | 0.3 to 0.6 s |
| Main weakness | Slow, coarse, sensitive to interference | Tires, and electrodes can detach |
| Status here | **Real** hardware and recordings | **Simulated**, sensor data from the MyoWare 2.0 guide [[17]](Documentation_MD/REFERENCES.md#ref-17) |

With both signals, the muscle starts the grasp and either signal keeps it. When the muscle became tired in the simulation, this held the object about **twice as long** as EMG alone (20.0 s against 9.2 s in Case 1, 22.5 s against 12.4 s in Case 2).

## 3. How the system works, step by step

1. **Electrodes.** The forehead gives a few tens of microvolts of EEG; the forearm gives up to about half a millivolt of EMG.
2. **Front end.** AD620 and TL072 amplify and filter the EEG. The EMG sensor does the same for the muscle and delivers its envelope.
3. **Conversion.** An ADS1115 converter and a microcontroller board (**ESP32 or Arduino**) digitise the signals. The existing recordings were made with an Arduino.
4. **Decision from EEG.** Every second, a window of 3 s gives 13 features and one state: *Focused*, *Relaxed* or *Sleepy*.
5. **Decision from EMG.** The envelope is scaled between rest and maximum contraction. Above 20 % for 0.25 s means *close*; below 12 % means *open*.
6. **Supervisor.** It accepts an EEG state only after three equal windows with a confidence of at least 0.5, combines both signals, and opens the hand after any fault.
7. **PID control.** One controller per actuator follows a smooth reference, slows down at the first contact and stops at the fingertip force limit.

Steps 4 to 7 run on the board itself, or on the computer in the simulation.

| Command | EEG | EMG | Hand |
|---|---|---|---|
| Close | Focused | Contraction above 20 % | Closes and holds, force limited |
| Open | Relaxed | Below 12 % | Opens |
| Safe | Sleepy, or no data for 2.5 s | Electrode off or cable cut | Opens |
| E-STOP | any | any | Opens and stays open |

## 4. What is real and what is simulated

| Part | Status | Evidence |
|---|---|---|
| EEG acquisition (electrodes, AD620, TL072, ADS1115, Arduino) | **Built and tested by the team** | Photographs, oscilloscope tests, 21 recordings of 2 December 2026 (19 usable) |
| EEG processing and classifier | Software, run on the real recordings | Pseudo-labels from k-means, so accuracy is self-consistency |
| EMG channel | **Simulated**; no EMG was recorded and no sensor was bought | Published sensor values |
| EMG sensor unit | **Designed** from the dimension drawing of the sensor board, not printed | STEP, STL, drawings |
| ESP32 board and Arduino wiring | **Designed, not built** | Circuit drawings, pin tables, parts list |
| Board programs (ESP32, Uno, Nano, Mega) | Compiled, tested on a PC and in **board emulators**, not on real boards | 28 automatic tests, 12 runs with emulated boards |
| Supervisor and PID | Software with a simulated plant | 44 scripted safety checks, 92 unit tests |
| Hand exoskeleton (Case 1) | Published open design of other authors; simulated here, not printed by us | CAD files and paper of HERO |
| Prosthetic hand (Case 2) | CAD assembly plus a new socket and EMG sensor unit; simulated, not printed, no stress analysis | STEP, STL, drawings, renders |
| MATLAB and OpenSim | MATLAB code run in GNU Octave, not in MATLAB itself; OpenSim 4.6 was run | Program files and results |
| Application for Windows | Built and tested on Windows; the program in the videos was filmed on a Linux computer from the same source | [Self-test result](Application/self_test_result.txt), [program with voice-over](14_Videos/Application/02_Application_Walkthrough.mp4) |

## 5. Repository map

Every folder is split into Case 1 and Case 2 where the content differs. **[CASES_MAP.md](Documentation_MD/CASES_MAP.md)** lists what belongs to which case.

| Folder | Contents |
|---|---|
| [`01_Hardware`](01_Hardware) | Proteus circuit of the EEG front end, ESP32 board, Arduino boards with the [Boards Guide](01_Hardware/Arduino_Boards/PDF/Boards_Guide.pdf) |
| [`02_Real_Test_Pictures`](02_Real_Test_Pictures) | Photos of the real bench tests, split into `Hardware` and `Software`, with an [explanation](02_Real_Test_Pictures/Test_Pictures_Guide.pdf) |
| [`03_CAD_SolidWorks`](03_CAD_SolidWorks) | CAD of both devices and of the EMG sensor units: SolidWorks, STEP, STL, drawings (PDF and images) |
| [`04_MATLAB`](04_MATLAB) | One program per case and signal, its code as PDF, and its results |
| [`05_Simulink`](05_Simulink) | One script per case that builds the Simulink model (not yet run in Simulink) |
| [`06_OpenSim`](06_OpenSim) | Muscle models per case and signal: model, input data, results, documentation as PDF |
| [`08_GUI`](08_GUI) | Source of the application: `icons`, `build`, `tests`, `cad_frames`, `software` |
| [`09_Data`](09_Data) | Raw and processed EEG recordings |
| [`10_Mechatronics_Simulation`](10_Mechatronics_Simulation) | Closed-loop runs and safety checks per case, explained in a PDF |
| [`11_Results`](11_Results) | All result figures, and [`All_Results.pdf`](11_Results/All_Results.pdf) with an explanation under each figure |
| [`12_Report`](12_Report) | [`Technical_Report`](12_Report/Technical_Report) and [`IEEE_Paper`](12_Report/IEEE_Paper) (PDF and DOCX) |
| [`13_Presentation`](13_Presentation) | Animated presentation with videos (PPTX) and its PDF |
| [`14_Videos`](14_Videos) | Videos: final project, Case 1, Case 2, application, hardware simulation |
| [`Application`](Application) | **`Application.exe`**, ready to start with a double click, and example outputs |
| [`Codes`](Codes) | Programs for the ESP32 and Arduino boards, one per case and signal |
| [`Images`](Images) | All pictures of the project, sorted by topic |
| [`Documentation_MD`](Documentation_MD) | Written guides: application, boards, mathematical model, references, folder map |
| [`references`](references) | Related paper |

| If you want to... | Start here |
|---|---|
| See the complete project in seven minutes | [Final project video](14_Videos/Final_Project/01_Final_Project.mp4), with English voice-over ([short version](14_Videos/Final_Project/02_Final_Project_Short.mp4)) |
| See every page of the program | [Application walkthrough](14_Videos/Application/02_Application_Walkthrough.mp4), with English voice-over |
| Start the program | [`Application.exe`](Application), then the [application guide](Documentation_MD/APPLICATION_GUIDE.md) |
| Connect a board | [Boards and programs](#7-boards-and-programs) and the [Boards Guide](01_Hardware/Arduino_Boards/PDF/Boards_Guide.pdf) |
| Check the engineering | [Mathematical model](Documentation_MD/MATHEMATICAL_MODEL.md) and the [technical report](12_Report/Technical_Report/Technical_Report.pdf) |
| See the CAD | [Case 1](#12-case-1-hand-exoskeleton), [Case 2](#13-case-2-prosthetic-hand) |
| Find the sources | [References](Documentation_MD/REFERENCES.md) |

<details><summary><b>Glossary</b></summary>

| Term | Meaning |
|---|---|
| EEG | Electroencephalography: electrical brain activity measured on the scalp |
| EMG | Electromyography: electrical muscle activity |
| BCI | Brain-computer interface: turns brain signals into commands |
| MVC | Maximum voluntary contraction: the strongest contraction of the user |
| Pseudo-label | A label produced by clustering (k-means) instead of by a person |
| Debounce | Accepting a decision only after several equal windows |
| Supervisor | The safety layer between the decision and the controller |
| Watchdog | A timer that opens the hand if no decision arrives for 2.5 s |
| E-STOP | Emergency stop: opens the hand and keeps it open |
| PID | Proportional-integral-derivative controller |
| Bowden cable | A cable in a flexible sleeve, as in a bicycle brake |
| MCP, PIP, DIP | The three finger joints, from the palm to the fingertip |
| STEP / STL | Neutral CAD format / mesh format for 3D printing |

</details>

## 6. Hardware and EEG acquisition

The EEG acquisition chain is the only part built by the team: **electrodes, AD620, TL072, ADS1115, Arduino**. The photographs below were taken on the bench during construction and testing.

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_2.jpg" alt="The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments." width="620"><br><sub><b>Fig. 5.</b> The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_4.jpg" alt="The analog stage next to the bench power supply that provides the dual supply rails." width="760"><br><sub><b>Fig. 6.</b> The analog stage next to the bench power supply that provides the dual supply rails.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_3.jpg" alt="A function generator set to 10 Hz, used as a known test input for the front end." width="760"><br><sub><b>Fig. 7.</b> A function generator set to 10 Hz, used as a known test input for the front end.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_5.jpg" alt="The oscilloscope shows the clean 10 Hz sine used as the input signal." width="620"><br><sub><b>Fig. 8.</b> The oscilloscope shows the clean 10 Hz sine used as the input signal.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_1.jpg" alt="The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen." width="760"><br><sub><b>Fig. 9.</b> The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_7.jpg" alt="Top view of the analog stage wiring on the breadboard." width="760"><br><sub><b>Fig. 10.</b> Top view of the analog stage wiring on the breadboard.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_6.jpg" alt="The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards." width="760"><br><sub><b>Fig. 11.</b> The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Hardware/Image_8.jpg" alt="The same board next to the laptop that receives the serial stream." width="760"><br><sub><b>Fig. 12.</b> The same board next to the laptop that receives the serial stream.</sub></p>

<p align="center"><img src="Images/02_Test_Pictures_Framed/Software/Image_1.jpg" alt="The live EEG plot on the laptop screen during a recording session." width="760"><br><sub><b>Fig. 13.</b> The live EEG plot on the laptop screen during a recording session.</sub></p>

The photographs show the real front end being tested with a known sine first and then used to record EEG.

### Circuit design and simulation

The analog front end was also simulated in Proteus ([`01_Hardware/Proteus_Circuit`](01_Hardware/Proteus_Circuit)). The schematic shows the AD620 and TL072 stages with the analysis graphs; the oscilloscope window shows four channels at different nodes of the chain.

<p align="center"><img src="01_Hardware/Proteus_Circuit/Images/Circuit_Design.png" alt="Proteus schematic of the analog front end." width="860"><br><sub><b>Fig. 14.</b> Proteus schematic of the analog front end.</sub></p>

<p align="center"><img src="01_Hardware/Proteus_Circuit/Images/Simulation.png" alt="Proteus digital oscilloscope during the simulation (four channels at different nodes)." width="860"><br><sub><b>Fig. 15.</b> Proteus digital oscilloscope during the simulation (four channels at different nodes).</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/03_sensing_chain.png" alt="The sensing chain from electrode to numbers." width="860"><br><sub><b>Fig. 16.</b> The sensing chain from electrode to numbers.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/04_frontend_bode.png" alt="Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference." width="860"><br><sub><b>Fig. 17.</b> Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/05_frontend_signals.png" alt="Signals at the front-end stages in simulation." width="860"><br><sub><b>Fig. 18.</b> Signals at the front-end stages in simulation.</sub></p>

### The EMG sensor unit (designed)

The selected sensor is the MyoWare 2.0 [[17]](Documentation_MD/REFERENCES.md#ref-17): it outputs the envelope of the muscle signal and connects to an analogue input of any board in Section 7. Each case has its own sensor unit on the palm side of the forearm, over the finger flexors: a tray, the sensor board, a lid with four M2 screws and three gel electrodes. In Case 1 a strap holds it on the arm, in Case 2 the tray is a part of the socket. The outline of the board and the three snap positions come from the dimension drawing of the maker. **The unit was not printed and the sensor was not bought.**

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/EMG_Sensor_Unit/Images/02_Exploded.png" alt="EMG sensor unit of Case 1 (left) and Case 2 (right), exploded view." width="48%"> <img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/EMG_Sensor_Unit/Images/02_Exploded.png" alt="EMG sensor unit of Case 1 (left) and Case 2 (right), exploded view." width="48%"><br><sub><b>Fig. 19.</b> EMG sensor unit of Case 1 (left) and Case 2 (right), exploded view.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/EMG_Sensor_Unit/Images/03_Skin_Side.png" alt="Side to the skin with the electrodes MID, END and REF: Case 1 (left), Case 2 (right)." width="48%"> <img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/EMG_Sensor_Unit/Images/03_Skin_Side.png" alt="Side to the skin with the electrodes MID, END and REF: Case 1 (left), Case 2 (right)." width="48%"><br><sub><b>Fig. 20.</b> Side to the skin with the electrodes MID, END and REF: Case 1 (left), Case 2 (right).</sub></p>

## 7. Boards and programs

Any of these boards can be connected with a USB cable. The application finds the board, reads its case and signal, and **starts the run by itself**; no button has to be pressed.

| Board | Case 1 (3 motors) | Case 2 (5 motors and a servo) | How the program gets on the board |
|---|---|---|---|
| **ESP32** DevKit | Signal and motors | Signal and motors | Button **Install** in the application |
| **Arduino Mega 2560** | Signal and motors | Signal and motors | Button **Install** in the application |
| **Arduino Uno, Nano** | Signal and motors | Signal only | Button **Install** in the application |
| Leonardo, Micro, Uno R4, Pico, STM32, ESP8266, Teensy and others | Signal only | Signal only | Arduino IDE, [`Any_Board_Signals.ino`](Codes/Other_Boards/Any_Board_Signals/Any_Board_Signals.ino) |

*Signal only* means that the board sends the EEG or the EMG and the hand moves on the screen. Until the sensor is switched on, the board sends a built-in test signal, which is marked TEST, and the motors stay off. The project can therefore be shown with only a board and a cable.

### The programs

| Signal | Case 1: exoskeleton | Case 2: prosthetic hand |
|---|---|---|
| EEG | [ESP32](Codes/Case1_Hand_Exoskeleton/EEG/Case1_EEG_ESP32/Case1_EEG_ESP32.ino) · [Arduino](Codes/Case1_Hand_Exoskeleton/EEG/Case1_EEG_Arduino/Case1_EEG_Arduino.ino) | [ESP32](Codes/Case2_Prosthetic_Hand/EEG/Case2_EEG_ESP32/Case2_EEG_ESP32.ino) · [Arduino](Codes/Case2_Prosthetic_Hand/EEG/Case2_EEG_Arduino/Case2_EEG_Arduino.ino) |
| EMG | [ESP32](Codes/Case1_Hand_Exoskeleton/EMG/Case1_EMG_ESP32/Case1_EMG_ESP32.ino) · [Arduino](Codes/Case1_Hand_Exoskeleton/EMG/Case1_EMG_Arduino/Case1_EMG_Arduino.ino) | [ESP32](Codes/Case2_Prosthetic_Hand/EMG/Case2_EMG_ESP32/Case2_EMG_ESP32.ino) · [Arduino](Codes/Case2_Prosthetic_Hand/EMG/Case2_EMG_Arduino/Case2_EMG_Arduino.ino) |

Every program is one complete file with the numbers of its device at the top: strokes, force limit, PID gains and pins.

### Update or change a board

1. Connect the board and open the page **Boards** in the application.
2. Press **Install**, choose the device and the signal, and wait 5 to 30 seconds. The run starts by itself.
3. To change the program, edit the `.ino` file in the Arduino IDE and press Upload.
4. With motors: test first with the motor supply off, then store the open and the closed position. The motors do not move before that.

<p align="center"><img src="Images/11_Application/08_Boards.png" alt="Page Boards and the window that installs the program on a board." width="48%"> <img src="Images/11_Application/09_Install_Program.png" alt="Page Boards and the window that installs the program on a board." width="48%"><br><sub><b>Fig. 21.</b> Page Boards and the window that installs the program on a board.</sub></p>

The full description with the wiring, the calibration and the messages is in the [Boards Guide (PDF)](01_Hardware/Arduino_Boards/PDF/Boards_Guide.pdf) and in [BOARDS_GUIDE.md](Documentation_MD/BOARDS_GUIDE.md).

<p align="center"><img src="01_Hardware/Arduino_Boards/Images/01_Signals_Only.png" alt="Wiring for the signals only (left) and Case 1 on the Uno or the Nano (right)." width="48%"> <img src="01_Hardware/Arduino_Boards/Images/02_Uno_Nano_Case1.png" alt="Wiring for the signals only (left) and Case 1 on the Uno or the Nano (right)." width="48%"><br><sub><b>Fig. 22.</b> Wiring for the signals only (left) and Case 1 on the Uno or the Nano (right).</sub></p>

<p align="center"><img src="01_Hardware/Arduino_Boards/Images/03_Mega_Case1.png" alt="Mega 2560: Case 1 (left) and Case 2 with five motors and the thumb servo (right)." width="48%"> <img src="01_Hardware/Arduino_Boards/Images/04_Mega_Case2.png" alt="Mega 2560: Case 1 (left) and Case 2 with five motors and the thumb servo (right)." width="48%"><br><sub><b>Fig. 23.</b> Mega 2560: Case 1 (left) and Case 2 with five motors and the thumb servo (right).</sub></p>

### Tests of the programs

| Test | Result |
|---|---|
| Compiled for ESP32, Uno, Nano and Mega 2560 | All programs; largest use of the program memory: ESP32 28 %, Uno 48 %, Mega 6 % |
| Same files compiled on a PC with the simulated hands ([`Codes/Test_on_PC`](Codes/Test_on_PC)) | 28 of 28 tests passed: features, decisions, force limit, E-STOP, cut wire, stuck sensor, detached electrode |
| Emulated Uno, Mega and ESP32 connected to the application, four programs each | 12 of 12: run started 0.5 to 1.7 s after plugging in, hand closed, hand opened after unplugging |
| Empty emulated Nano | Recognised, program installed in 5.0 s, run started |

**No real board has been tested yet.** The emulators check the logic, the messages and the timing, not the wiring and the noise.

### ESP32 board for both cases

The recordings were made with an Arduino, which reached only 37 samples per second because of its slow text output; the new programs read the EEG at 250 samples per second. The ESP32 board has the parts for both devices: three motor drivers for Case 1, five and the thumb servo for Case 2 [[51]](Documentation_MD/REFERENCES.md#ref-51).

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/Images/01_Overview.png" alt="ESP32 universal board: one circuit for Case 1 and Case 2." width="860"><br><sub><b>Fig. 24.</b> ESP32 universal board: one circuit for Case 1 and Case 2.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/Images/02_Power_and_EStop.png" alt="Power supply, battery measurement and the normally closed E-STOP." width="860"><br><sub><b>Fig. 25.</b> Power supply, battery measurement and the normally closed E-STOP.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/Images/03_Motor_Channel.png" alt="One motor channel: DRV8871 driver with current limit and end switches." width="860"><br><sub><b>Fig. 26.</b> One motor channel: DRV8871 driver with current limit and end switches.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/Images/04_Sensors.png" alt="Position, fingertip force, EEG and EMG inputs." width="860"><br><sub><b>Fig. 27.</b> Position, fingertip force, EEG and EMG inputs.</sub></p>

| Protection | How |
|---|---|
| Motor current | One resistor per driver: 2.1 A in Case 1, 0.32 A in Case 2, independent of the program |
| End of stroke | End switches in the motor line |
| Cut wire | Every healthy sensor signal stays away from 0 V and 3.3 V, and the E-STOP is normally closed |
| EEG amplifier | Two separate 9 V batteries, so no motor current flows through its ground |

The complete drawings are in [`ESP32_Universal_Board.pdf`](01_Hardware/ESP32_Universal_Board/PDF/ESP32_Universal_Board.pdf), the pin table and the parts list in [`Wiring_and_Parts.xlsx`](01_Hardware/ESP32_Universal_Board/Wiring_and_Parts.xlsx).

## 8. Data audit and signal processing

[`09_Data`](09_Data) holds 21 raw recordings of 2 December 2026 (19 usable, 41 minutes, 2,306 windows of 3 s) in `raw_recordings` and the computed features in `processed`.

**What the audit found.**

- The effective sampling rate was **37 Hz**, limited by 9600 baud text output, not by the Arduino delay.
- At 37 Hz the 50 Hz mains interference **aliases to 13 Hz**, inside the EEG alpha and beta range.
- Voltages were printed with two decimals, giving **10 mV steps**, although one ADS1115 step is 0.125 mV.

<p align="center"><img src="11_Results/04_Data_and_Signals/07_data_audit.png" alt="Data audit of the recordings: sampling rate, duration and signal properties per recording." width="860"><br><sub><b>Fig. 28.</b> Data audit of the recordings: sampling rate, duration and signal properties per recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/02_spectrogram_182556.png" alt="Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference." width="860"><br><sub><b>Fig. 29.</b> Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference.</sub></p>

**Python modules** in [`08_GUI/software/eegbio`](08_GUI/software/eegbio):

| Module | Role |
|---|---|
| `io.py` | Load recordings and serial streams |
| `preprocess.py` | Quality gate, filtering, notch and cleaning |
| `features.py` | 13 scale-free features per 3 s window (hop 1 s) |
| `states.py` | State definitions and state estimator |
| `boards.py` | Finds, identifies and programs the boards (ESP32 and Arduino) |
| `emg.py` | Simulated EMG signal, envelope, thresholds and command |
| `controller.py` | Safety supervisor, set-point shaper and PID |
| `actuator.py`, `simulation.py` | Linear actuators, HERO cable model, linkage model, closed-loop simulation |
| `report.py`, `export.py` | Run report as PDF, formatted Excel file, CSV and image |
| `hands.py`, `view3d.py` | 3D hands of the application |
| `arabic.py` | Arabic texts |
| `config.py` | Parameters |

The features are the relative band powers, the engagement index, Hjorth parameters [[45]](Documentation_MD/REFERENCES.md#ref-45), zero-crossing rate and kurtosis; the power spectrum uses Welch's method [[44]](Documentation_MD/REFERENCES.md#ref-44) and the engagement index follows [[41]](Documentation_MD/REFERENCES.md#ref-41).

<p align="center"><img src="11_Results/04_Data_and_Signals/06_data_cleaning_examples.png" alt="Examples of data cleaning on a recording." width="860"><br><sub><b>Fig. 30.</b> Examples of data cleaning on a recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/08_cleaning_study.png" alt="Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap." width="860"><br><sub><b>Fig. 31.</b> Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap.</sub></p>

The cleaning study shows that **part of the pseudo-label structure comes from mains interference and session differences**, not only from brain state. This is why the classification result below is reported as self-consistency.

## 9. State classification

Three classes (Sleepy 1,853, Focused 303 and Relaxed 150 windows) were defined by k-means clustering because the recordings carry no ground-truth labels. A Random Forest on the 13 features reproduces them with **98.4 % accuracy** (balanced accuracy 97.5 %, macro-F1 0.966) when whole recordings are held out (5-fold GroupKFold), against 80.4 % for the majority baseline and 13.6 % for the original voltage rule.

<p align="center"><img src="11_Results/04_Data_and_Signals/01_example_windows_per_state.png" alt="Example EEG windows for each state." width="860"><br><sub><b>Fig. 32.</b> Example EEG windows for each state.</sub></p>

<p align="center"><img src="11_Results/01_Classification/00_classifier_evaluation_overview.png" alt="Classifier evaluation overview." width="860"><br><sub><b>Fig. 33.</b> Classifier evaluation overview.</sub></p>

<p align="center"><img src="11_Results/01_Classification/01_confusion_matrix_random_forest.png" alt="Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages)." width="860"><br><sub><b>Fig. 34.</b> Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages).</sub></p>

<p align="center"><img src="11_Results/01_Classification/04_feature_importance.png" alt="Feature importance: which of the 13 features the Random Forest relies on." width="860"><br><sub><b>Fig. 35.</b> Feature importance: which of the 13 features the Random Forest relies on.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/09_pseudo_label_by_recording.png" alt="Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect." width="860"><br><sub><b>Fig. 36.</b> Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect.</sub></p>

The trained model is in [`08_GUI/software/models`](08_GUI/software/models). The MATLAB port uses a simpler nearest-centroid classifier exported from the Python model.

## 10. EMG channel (simulated)

No EMG was recorded in this project. The signal is generated from a muscle activation, band-limited noise, mains interference and the published gain and envelope filter of the MyoWare 2.0 sensor. The user calibrates once: rest, then one maximum contraction. The normalised envelope closes the hand above 0.20 for 0.25 s and opens it below 0.12.

<p align="center"><img src="11_Results/05_EMG/01_emg_signal_chain_case1.png" alt="EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand." width="860"><br><sub><b>Fig. 37.</b> EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand.</sub></p>

| Result (simulation) | Case 1 | Case 2 |
|---|---|---|
| Contraction that is detected reliably | 30 % of the maximum | 25 % of the maximum |
| Decision delay at that level | 0.42 s | 0.58 s |
| False closings in 200 rest trials | 0 | 0 |

<p align="center"><img src="11_Results/05_EMG/02_emg_detection_case1.png" alt="Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG)." width="860"><br><sub><b>Fig. 38.</b> Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG).</sub></p>

<p align="center"><img src="11_Results/05_EMG/02_emg_detection_case2.png" alt="The same for Case 2 (simulated EMG)." width="860"><br><sub><b>Fig. 39.</b> The same for Case 2 (simulated EMG).</sub></p>

## 11. Control and safety supervisor

**Priorities of the supervisor:** E-STOP, then lost signal or watchdog, then *Sleepy*, then *close*, then *open*. Every fault gives the same response: the hand opens.

**Fusion.** The combined level is `u = 0.6 · EMG + 0.4 · EEG`. The muscle starts a grasp, and either signal keeps it. If one signal fails, the other one continues alone.

**Force limit.** At the first contact, the reference is set back to the measured position and the finger continues slowly. At 95 % of the limit (3 N in Case 1, 7 N in Case 2) the finger stops, and above 105 % it moves back. With EMG, a stronger contraction allows more force.

**Sensor faults.** A force signal outside the possible range, or an actuator that gets voltage but does not move, is a fault: the hand opens without using the sensors and stays open until the E-STOP is pressed and released.

<p align="center"><img src="11_Results/02_Control/02_step_response.png" alt="Closing without an object: reference and position of the middle-finger actuator of both devices." width="860"><br><sub><b>Fig. 40.</b> Closing without an object: reference and position of the middle-finger actuator of both devices.</sub></p>

<p align="center"><img src="11_Results/02_Control/03_gain_robustness.png" alt="Robustness to the PID gains: tracking error and peak fingertip force." width="860"><br><sub><b>Fig. 41.</b> Robustness to the PID gains: tracking error and peak fingertip force.</sub></p>

### Safety verification

Twenty-two checks were run for each device ([Case 1](10_Mechatronics_Simulation/Case1_Hand_Exoskeleton/safety_checks.csv), [Case 2](10_Mechatronics_Simulation/Case2_Prosthetic_Hand/safety_checks.csv)). Each folder also has a PDF that explains the simulation. **All 44 passed, in simulation.**

<p align="center"><img src="11_Results/03_Safety/01_safety_table.png" alt="Safety checks of both devices with the measured values." width="860"><br><sub><b>Fig. 42.</b> Safety checks of both devices with the measured values.</sub></p>

<p align="center"><img src="11_Results/03_Safety/02_safety_scenarios.png" alt="E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time." width="860"><br><sub><b>Fig. 43.</b> E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time.</sub></p>

**Stiff objects.** An object five times stiffer than the design value is the hardest test. An earlier version of the controller reached 20.7 N with the prosthetic hand; the slow approach after the contact reduces this to **7.4 N** (3.1 N with the exoskeleton). On a real board, the current limit of the motor driver is a second barrier.

**What the checks do not show.** They prove that the logic is complete, not that a device is safe. They must be repeated on the real hardware before a person uses it. A force sensor that reads too low cannot be detected, so the sensors must be calibrated regularly.

## 12. Case 1: hand exoskeleton

The device is **HERO** (*Hand Exoskeleton for Rehabilitation Objectives*) by Araujo and co-authors [[15]](Documentation_MD/REFERENCES.md#ref-15). It is a complete, published and tested design for the intended users, its CAD files are open [[16]](Documentation_MD/REFERENCES.md#ref-16), and its cables keep the heavy parts away from the weak hand. **The mechanical design and the CAD files are the work of its authors**; the control, the EMG channel, the simulations and the muscle analysis were made in this project.

> **Licence of the CAD files:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 (CC BY-NC-SA 4.0), [Thingiverse thing 4819739](https://www.thingiverse.com/thing:4819739). They are not covered by the MIT licence of this repository.

| Property | Value (published by the authors) |
|---|---|
| Glove | PLA parts printed on two layers of tulle fabric, about 102 g on the hand |
| Actuators | Three: index + little (50 mm stroke), middle + ring (60 mm), thumb (40 mm) |
| Drive | 6 V DC gear motor, M6 × 1 screw, up to 81.9 N at 12 V |
| Force that reaches the glove | 62 % (friction of the cable over 180° of bend) |
| Actuators and electronics | About 1.4 kg, worn on the leg |
| Material cost | About US$ 125 |

The files were sorted and given English names; the geometry of HERO was not changed. SolidWorks originals, STEP, STL, assemblies and drawings are in [`03_CAD_SolidWorks/Case1_Hand_Exoskeleton`](03_CAD_SolidWorks/Case1_Hand_Exoskeleton). The EMG sensor unit is an addition of this project.

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/04_authors_photos.png" alt="HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 44.</b> HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/02_top_view.png" alt="HERO glove before mounting, with the function of each group of parts (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 45.</b> HERO glove before mounting, with the function of each group of parts (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/03_actuator.png" alt="One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="760"><br><sub><b>Fig. 46.</b> One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/08_actuator_exploded.png" alt="The actuator in exploded view." width="760"><br><sub><b>Fig. 47.</b> The actuator in exploded view.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/09_actuator_stroke.png" alt="The actuator pushes the cable to bend the finger and pulls it to open the hand." width="760"><br><sub><b>Fig. 48.</b> The actuator pushes the cable to bend the finger and pulls it to open the hand.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/10_complete_system.png" alt="Complete system: glove, Bowden cables and three actuators." width="760"><br><sub><b>Fig. 49.</b> Complete system: glove, Bowden cables and three actuators.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/05_worn_grasp.png" alt="The glove closes the hand on a cylinder of 40 mm (render; the pose comes from the simulation)." width="760"><br><sub><b>Fig. 50.</b> The glove closes the hand on a cylinder of 40 mm (render; the pose comes from the simulation).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/07_palm_side_EMG.png" alt="Palm side: the EMG sensor unit added in this project (orange) over the finger flexors." width="620"><br><sub><b>Fig. 51.</b> Palm side: the EMG sensor unit added in this project (orange) over the finger flexors.</sub></p>

<details><summary><b>Drawings of Case 1 (4 figures, click to open)</b></summary>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Drawings/Images/D1_Glove.png" alt="Drawing D1: glove." width="860"><br><sub><b>Fig. 52.</b> Drawing D1: glove.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Drawings/Images/D2_Actuator.png" alt="Drawing D2: actuator." width="860"><br><sub><b>Fig. 53.</b> Drawing D2: actuator.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Drawings/Images/D3_BOM_Mass.png" alt="Drawing D3: parts list." width="860"><br><sub><b>Fig. 54.</b> Drawing D3: parts list.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Drawings/Images/D4_EMG_Sensor_Unit.png" alt="Drawing D4: EMG sensor unit of Case 1." width="860"><br><sub><b>Fig. 55.</b> Drawing D4: EMG sensor unit of Case 1.</sub></p>

</details>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/EMG_Sensor_Unit/Images/01_Assembled.png" alt="EMG sensor unit: assembled and in section." width="48%"> <img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/EMG_Sensor_Unit/Images/04_Section.png" alt="EMG sensor unit: assembled and in section." width="48%"><br><sub><b>Fig. 56.</b> EMG sensor unit: assembled and in section.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/06_Case1_Exoskeleton/01_mechanics.png" alt="Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose." width="860"><br><sub><b>Fig. 57.</b> Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose.</sub></p>

<p align="center"><img src="11_Results/06_Case1_Exoskeleton/02_closed_loop_eeg.png" alt="Case 1 driven by the real EEG recording 182556 (simulated exoskeleton)." width="860"><br><sub><b>Fig. 58.</b> Case 1 driven by the real EEG recording 182556 (simulated exoskeleton).</sub></p>

<p align="center"><img src="11_Results/06_Case1_Exoskeleton/03_closed_loop_emg.png" alt="Case 1 driven by simulated EMG: three contractions of different strength." width="860"><br><sub><b>Fig. 59.</b> Case 1 driven by simulated EMG: three contractions of different strength.</sub></p>

<p align="center"><img src="11_Results/06_Case1_Exoskeleton/04_eeg_emg_fusion.png" alt="Case 1 with a tired muscle: EMG alone opens after 9.2 s, EEG and EMG together hold for 20.0 s." width="860"><br><sub><b>Fig. 60.</b> Case 1 with a tired muscle: EMG alone opens after 9.2 s, EEG and EMG together hold for 20.0 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 4.23 s | 4.23 s |
| Mean / peak fingertip force | 2.61 / 2.94 N | 1.26 / 2.94 N |
| Peak actuator force (limit 81.9 N) | 78.4 N | 78.4 N |
| Release after the E-STOP | 1.72 s | 1.83 s |

## 13. Case 2: prosthetic hand

The hand is a CAD assembly of 49 parts ([`Assem1.STEP`](03_CAD_SolidWorks/Case2_Prosthetic_Hand/Original_Assembly/Assem1.STEP)). Its geometry was not changed. This project separated and named the parts, worked out the mechanism from the pin positions, and added what a user with a forearm amputation needs: **a socket, an EMG sensor unit, and a box for the battery and the electronics**.

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/01_open.png" alt="Case 2 with forearm shell, socket and electronics box, open hand." width="860"><br><sub><b>Fig. 61.</b> Case 2 with forearm shell, socket and electronics box, open hand.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/06_finger_linkage.png" alt="Finger linkage: one actuator bends three joints in a fixed relation." width="860"><br><sub><b>Fig. 62.</b> Finger linkage: one actuator bends three joints in a fixed relation.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/04_inside_actuators.png" alt="View into the palm: five linear actuators and the thumb servo." width="860"><br><sub><b>Fig. 63.</b> View into the palm: five linear actuators and the thumb servo.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/07_thumb_opposition.png" alt="The servo turns the thumb by about 50° into opposition." width="860"><br><sub><b>Fig. 64.</b> The servo turns the thumb by about 50° into opposition.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/03_palm_side_EMG.png" alt="Palm side with the EMG sensor unit (orange lid) over the residual finger flexors." width="860"><br><sub><b>Fig. 65.</b> Palm side with the EMG sensor unit (orange lid) over the residual finger flexors.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/05_exploded.png" alt="Exploded view." width="860"><br><sub><b>Fig. 66.</b> Exploded view.</sub></p>

| Property | Value |
|---|---|
| Length / palm width | 427 mm (129 mm socket) / 82 mm |
| Mass | About 763 g with the socket, about 500 g without it (estimate, solid PLA) |
| Actuators | 5 linear actuators, 20 mm stroke, up to 45 N; PQ12 type **assumed** from shape and size [[50]](Documentation_MD/REFERENCES.md#ref-50) |
| Highest fingertip force | 19 to 26 N for the fingers, 8.3 N for the thumb |
| Files | 59 parts as STEP and STL, two assemblies (open, grasp), five drawing sheets |

<details><summary><b>Drawings of Case 2 (5 figures, click to open)</b></summary>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/Images/D1_Overall.png" alt="Drawing D1: overall dimensions." width="860"><br><sub><b>Fig. 67.</b> Drawing D1: overall dimensions.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/Images/D2_Finger_Linkage.png" alt="Drawing D2: pin distances of every finger and joint angles of the index finger." width="860"><br><sub><b>Fig. 68.</b> Drawing D2: pin distances of every finger and joint angles of the index finger.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/Images/D3_Section_EMG.png" alt="Drawing D3: section through the socket at the EMG site." width="860"><br><sub><b>Fig. 69.</b> Drawing D3: section through the socket at the EMG site.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/Images/D4_BOM_Mass.png" alt="Drawing D4: parts list and mass estimate." width="860"><br><sub><b>Fig. 70.</b> Drawing D4: parts list and mass estimate.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/Images/D5_EMG_Sensor_Unit.png" alt="Drawing D5: EMG sensor unit of Case 2." width="860"><br><sub><b>Fig. 71.</b> Drawing D5: EMG sensor unit of Case 2.</sub></p>

</details>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/EMG_Sensor_Unit/Images/01_Assembled.png" alt="EMG sensor unit: assembled and in section." width="48%"> <img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/EMG_Sensor_Unit/Images/04_Section.png" alt="EMG sensor unit: assembled and in section." width="48%"><br><sub><b>Fig. 72.</b> EMG sensor unit: assembled and in section.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/07_Case2_Prosthetic_Hand/01_mechanics.png" alt="Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force." width="860"><br><sub><b>Fig. 73.</b> Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force.</sub></p>

<p align="center"><img src="11_Results/07_Case2_Prosthetic_Hand/02_closed_loop_eeg.png" alt="Case 2 driven by the real EEG recording 182556 (simulated hand)." width="860"><br><sub><b>Fig. 74.</b> Case 2 driven by the real EEG recording 182556 (simulated hand).</sub></p>

<p align="center"><img src="11_Results/07_Case2_Prosthetic_Hand/03_closed_loop_emg.png" alt="Case 2 driven by simulated EMG of the residual forearm." width="860"><br><sub><b>Fig. 75.</b> Case 2 driven by simulated EMG of the residual forearm.</sub></p>

<p align="center"><img src="11_Results/07_Case2_Prosthetic_Hand/04_eeg_emg_fusion.png" alt="Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.5 s." width="860"><br><sub><b>Fig. 76.</b> Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.5 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 0.60 s | 0.60 s |
| Mean / peak fingertip force | 6.52 / 6.85 N | 3.99 / 6.86 N |
| Peak rod force (limit 45 N) | 39.5 N | 39.5 N |
| Release after the E-STOP | 0.36 s | 0.36 s |

<p align="center"><img src="11_Results/07_Case2_Prosthetic_Hand/05_multichannel_eeg.png" alt="Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected." width="860"><br><sub><b>Fig. 77.</b> Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected.</sub></p>

## 14. Mathematical model

All equations, with symbols and numbers, are in **[MATHEMATICAL_MODEL.md](Documentation_MD/MATHEMATICAL_MODEL.md)**. The main relations are:

| Model | Relation |
|---|---|
| EMG level | $u = (y - y_{rest})/(y_{MVC} - y_{rest})$ |
| Fusion | $u_f = 0.6\,u_{EMG} + 0.4\,u_{EEG}$ |
| Controller | $V = K_p e + K_i\int e\,dt - K_d\,\dot y$, with $|V| \le 12$ V |
| Actuator | $\tau\,\dot v = v_0 V/V_{max} - (v_0/F_0)\,F - v$ |
| Exoskeleton cable | $F = \dfrac{n}{\eta}\cdot\dfrac{\kappa k\,q_{MCP} + N L}{r}$, with $\eta = e^{-\mu\theta} = 0.62$ |
| Prosthetic finger | $F = N\,G + F_{friction}$, with $G = dx/ds$ from the linkage |

## 15. MATLAB

There is one folder per case and signal, and **one single file per folder** that contains everything: signal processing, decision, supervisor, controller, device model, figures and numbers. Open the file and press Run; the results go to the folder `results` next to it.

| File | What it does |
|---|---|
| [`Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m) ([code as PDF](04_MATLAB/Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg_code.pdf)) | Reads a real EEG recording and moves the exoskeleton |
| [`Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m) ([code as PDF](04_MATLAB/Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg_code.pdf)) | Generates the EMG, detects contractions and moves the exoskeleton |
| [`Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m`](04_MATLAB/Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m) ([code as PDF](04_MATLAB/Case2_Prosthetic_Hand/EEG/case2_hand_eeg_code.pdf)) | Reads a real EEG recording and moves the prosthetic hand |
| [`Case2_Prosthetic_Hand/EMG/case2_hand_emg.m`](04_MATLAB/Case2_Prosthetic_Hand/EMG/case2_hand_emg.m) ([code as PDF](04_MATLAB/Case2_Prosthetic_Hand/EMG/case2_hand_emg_code.pdf)) | EMG of the residual forearm and the prosthetic hand |

The code uses no toolboxes. It was run in **GNU Octave**, not in MATLAB itself; the results agree with the Python simulation within 0.1 s and 0.1 N.

<details><summary><b>MATLAB results (6 figures, click to open)</b></summary>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/01_eeg_signal_and_states.png" alt="MATLAB, EEG: real recording 182556, decided states and spectra." width="860"><br><sub><b>Fig. 78.</b> MATLAB, EEG: real recording 182556, decided states and spectra.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/04_closed_loop_recording.png" alt="MATLAB, Case 1 with EEG: closed loop on the recording." width="860"><br><sub><b>Fig. 79.</b> MATLAB, Case 1 with EEG: closed loop on the recording.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 1 with EMG: closed loop." width="860"><br><sub><b>Fig. 80.</b> MATLAB, Case 1 with EMG: closed loop.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/03_hand_mechanics.png" alt="MATLAB, Case 2: mechanics of the hand." width="860"><br><sub><b>Fig. 81.</b> MATLAB, Case 2: mechanics of the hand.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/05_safety_test.png" alt="MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog." width="860"><br><sub><b>Fig. 82.</b> MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 2 with EMG: closed loop." width="860"><br><sub><b>Fig. 83.</b> MATLAB, Case 2 with EMG: closed loop.</sub></p>

</details>

## 16. OpenSim musculoskeletal models

OpenSim [[54]](Documentation_MD/REFERENCES.md#ref-54) [[55]](Documentation_MD/REFERENCES.md#ref-55) answers what the control model cannot: what do the muscles have to do? The four studies follow the same folders, each with the model (`.osim`), the input data, the motion (`.mot`), the results and a documentation as PDF. All four were run with OpenSim 4.6.

### Case 1 with EEG: the hand is passive

The cables do all the work. A relaxed hand needs at most 9.0 N from the actuator. With muscle tone (spasticity), **opening** is the hard movement: 17.4, 29.1 and 57.4 N at 5, 10 and 20 % tone, all within the 81.9 N of HERO.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/Results/Images/03_hand_poses.png" alt="Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand." width="860"><br><sub><b>Fig. 84.</b> Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/Results/Images/01_cable_force_and_muscle_length.png" alt="Actuator force for different muscle tone, and fibre length during closing." width="860"><br><sub><b>Fig. 85.</b> Actuator force for different muscle tone, and fibre length during closing.</sub></p>

### Case 1 with EMG: muscle and exoskeleton share the grip

A hand with 20 % of the normal strength gives only 0.48 N at the EMG threshold; the exoskeleton raises this to up to 3.0 N. While holding, the muscle gives 34 % of the force and the exoskeleton 66 %.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/Results/Images/03_hand_poses.png" alt="Case 1 with EMG: the flexors are active (red) and the cable adds force." width="860"><br><sub><b>Fig. 86.</b> Case 1 with EMG: the flexors are active (red) and the cable adds force.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/Results/Images/02_session_emg.png" alt="Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force." width="860"><br><sub><b>Fig. 87.</b> Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force.</sub></p>

### Case 2 with EEG: carrying the prosthesis

| Situation (elbow at 90°) | Elbow torque | Highest flexor activation |
|---|---|---|
| Natural arm | 2.91 N·m | 3.7 % |
| Arm with prosthesis | 2.29 N·m | 3.6 % |
| Natural arm with 0.5 kg in the hand | 4.65 N·m | 6.1 % |
| Prosthesis with 0.5 kg in the hand | 4.03 N·m | 6.4 % |

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/Results/Images/03_arm_poses.png" alt="Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation." width="860"><br><sub><b>Fig. 88.</b> Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/Results/Images/01_elbow_load.png" alt="Elbow torque, muscle effort and moment arms with and without the prosthesis." width="860"><br><sub><b>Fig. 89.</b> Elbow torque, muscle effort and moment arms with and without the prosthesis.</sub></p>

### Case 2 with EMG: the residual muscle as a signal source

The residual flexor no longer moves a joint but can still contract: 80 N at the EMG threshold, with a shortening of only 4.9 mm at full effort. Its length changes with the elbow, so the EMG should be calibrated with the elbow bent and checked with the elbow straight.

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/Results/Images/03_arm_poses.png" alt="Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent." width="860"><br><sub><b>Fig. 90.</b> Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/Results/Images/01_residual_muscle.png" alt="Residual finger flexor: force, effect of the fixation length and of the elbow angle." width="860"><br><sub><b>Fig. 91.</b> Residual finger flexor: force, effect of the fixation length and of the elbow angle.</sub></p>

| Documentation | EEG | EMG |
|---|---|---|
| Case 1 | [PDF](06_OpenSim/Case1_Hand_Exoskeleton/EEG/Case1_EEG_OpenSim_Documentation.pdf) | [PDF](06_OpenSim/Case1_Hand_Exoskeleton/EMG/Case1_EMG_OpenSim_Documentation.pdf) |
| Case 2 | [PDF](06_OpenSim/Case2_Prosthetic_Hand/EEG/Case2_EEG_OpenSim_Documentation.pdf) | [PDF](06_OpenSim/Case2_Prosthetic_Hand/EMG/Case2_EMG_OpenSim_Documentation.pdf) |

## 17. The application

**[`Application.exe`](Application) starts with a double click.** It needs no installation and no internet connection. The same program can be started from the source with [`08_GUI/start_application.py`](08_GUI/start_application.py). It runs the whole chain for both devices, with a board or without any hardware, in English and Arabic, with a light and a dark theme.

<p align="center"><img src="Images/11_Application/01_Start_Page.png" alt="Start page: one card for each device with its last session, Start and Demo." width="900"><br><sub><b>Fig. 92.</b> Start page: one card for each device with its last session, Start and Demo.</sub></p>

### Live page

Only the plots and inputs of the selected signal are shown. The red **E-STOP** stays at the same place on every page.

<p align="center"><img src="Images/11_Application/03_Case1_EEG.png" alt="Case 1 controlled by EEG: a real recording is replayed." width="900"><br><sub><b>Fig. 93.</b> Case 1 controlled by EEG: a real recording is replayed.</sub></p>

<p align="center"><img src="Images/11_Application/05_Case2_EMG.png" alt="Case 2 controlled by EMG (simulated). The slider sets the muscle contraction." width="900"><br><sub><b>Fig. 94.</b> Case 2 controlled by EMG (simulated). The slider sets the muscle contraction.</sub></p>

<p align="center"><img src="Images/11_Application/04_Case1_EEG_and_EMG.png" alt="Case 1 controlled by EEG and EMG together." width="900"><br><sub><b>Fig. 95.</b> Case 1 controlled by EEG and EMG together.</sub></p>

<p align="center"><img src="Images/11_Application/10_Live_from_Arduino.png" alt="Live page driven by an Arduino Mega 2560 (emulator) with its built-in test signal." width="900"><br><sub><b>Fig. 96.</b> Live page driven by an Arduino Mega 2560 (emulator) with its built-in test signal.</sub></p>

<p align="center"><img src="Images/11_Application/06_Case2_E_STOP.png" alt="Case 2 after the E-STOP: the hand is open and stays open until the button is pressed again." width="900"><br><sub><b>Fig. 97.</b> Case 2 after the E-STOP: the hand is open and stays open until the button is pressed again.</sub></p>

### Closure, pressure and force colours

| Value | Meaning |
|---|---|
| **Closure** | 0 % is the open hand, 100 % means that the fingers touch the object |
| **Pressure** | Highest fingertip force in percent of the force limit (at most 3 N in Case 1, 7 N in Case 2) |
| **Finger colour** | Green at the first contact, yellow at half of the limit, red at the limit |

<p align="center"><img src="Images/11_Application/14_Hand_3D_Views.png" alt="3D view of both devices from different sides. Drag to turn, wheel to zoom, double click for the first view." width="900"><br><sub><b>Fig. 98.</b> 3D view of both devices from different sides. Drag to turn, wheel to zoom, double click for the first view.</sub></p>

### Presentation mode, Arabic and dark theme

F11 fills the screen with large text for an audience. The Arabic interface is laid out from right to left.

<p align="center"><img src="Images/11_Application/02_Presentation_Mode.png" alt="Presentation mode." width="900"><br><sub><b>Fig. 99.</b> Presentation mode.</sub></p>

<p align="center"><img src="Images/11_Application/18_Arabic_Live.png" alt="Live page in Arabic: light theme (left) and dark theme (right)." width="48%"> <img src="Images/11_Application/20_Arabic_Dark_Live.png" alt="Live page in Arabic: light theme (left) and dark theme (right)." width="48%"><br><sub><b>Fig. 100.</b> Live page in Arabic: light theme (left) and dark theme (right).</sub></p>

<p align="center"><img src="Images/11_Application/15_Dark_Start_Page.png" alt="Dark theme in English: start page and live page." width="48%"> <img src="Images/11_Application/16_Dark_Live.png" alt="Dark theme in English: start page and live page." width="48%"><br><sub><b>Fig. 101.</b> Dark theme in English: start page and live page.</sub></p>

### Other pages

<p align="center"><img src="Images/11_Application/07_Actuators.png" alt="Page Actuators (travel, goal, force and voltage of every motor) and page Runs (finished runs compared)." width="48%"> <img src="Images/11_Application/11_Runs.png" alt="Page Actuators (travel, goal, force and voltage of every motor) and page Runs (finished runs compared)." width="48%"><br><sub><b>Fig. 102.</b> Page Actuators (travel, goal, force and voltage of every motor) and page Runs (finished runs compared).</sub></p>

<p align="center"><img src="Images/11_Application/12_Results.png" alt="Page Results and page About." width="48%"> <img src="Images/11_Application/13_About.png" alt="Page Results and page About." width="48%"><br><sub><b>Fig. 103.</b> Page Results and page About.</sub></p>

### Exports

Every run can be saved as a PDF report, a formatted Excel file, a CSV file and an image. All of them carry the logos, the names, the settings of the run and the results. Files produced by the application:

| Run | Files |
|---|---|
| Case 1, EEG | [PDF](Application/Example_Outputs/Case1_EEG/Run_Report.pdf) · [Excel](Application/Example_Outputs/Case1_EEG/Run_Report.xlsx) · [CSV](Application/Example_Outputs/Case1_EEG/Run_Data.csv) · [image](Application/Example_Outputs/Case1_EEG/Run_Report.png) |
| Case 1, EMG | [PDF](Application/Example_Outputs/Case1_EMG/Run_Report.pdf) · [Excel](Application/Example_Outputs/Case1_EMG/Run_Report.xlsx) · [CSV](Application/Example_Outputs/Case1_EMG/Run_Data.csv) · [image](Application/Example_Outputs/Case1_EMG/Run_Report.png) |
| Case 2, EEG | [PDF](Application/Example_Outputs/Case2_EEG/Run_Report.pdf) · [Excel](Application/Example_Outputs/Case2_EEG/Run_Report.xlsx) · [CSV](Application/Example_Outputs/Case2_EEG/Run_Data.csv) · [image](Application/Example_Outputs/Case2_EEG/Run_Report.png) |
| Case 2, EMG | [PDF](Application/Example_Outputs/Case2_EMG/Run_Report.pdf) · [Excel](Application/Example_Outputs/Case2_EMG/Run_Report.xlsx) · [CSV](Application/Example_Outputs/Case2_EMG/Run_Data.csv) · [image](Application/Example_Outputs/Case2_EMG/Run_Report.png) |

<p align="center"><img src="Application/Example_Outputs/Case2_EMG/Run_Report.png" alt="Image export of a run: Case 2 with EMG (simulated)." width="760"><br><sub><b>Fig. 104.</b> Image export of a run: Case 2 with EMG (simulated).</sub></p>

### How to use it

1. Connect a board and wait two seconds, or press **Start** or **Demo** on the card of a device.
2. Choose the control signal: **EEG**, **EMG** or **EEG + EMG**.
3. Without a board, choose the source: manual states or a recording. For EMG, move the muscle slider.
4. Try the faults: **E-STOP** (Esc), *signal lost*, *electrode off*, broken force wire, stuck position sensor, weak battery. The hand opens or keeps its limit.
5. **Demo mode** (F7) plays an automatic scenario; **Presentation** (F11) shows it full screen.
6. **Export** writes the report (Ctrl+P), Excel, CSV and image.

The [application guide](Documentation_MD/APPLICATION_GUIDE.md) describes every page, how to share the program, and how to build it again.

## 18. Videos

Click a picture to open the video. The devices in the videos are simulations.

| Preview | Video | Content |
|---|---|---|
| <a href="14_Videos/Final_Project/01_Final_Project.mp4"><img src="Images/12_Videos/01_Final_Project.jpg" width="300" alt="Final project"></a> | [Final project](14_Videos/Final_Project/01_Final_Project.mp4) | **Start here.** The complete project from the idea to the results, seven minutes, with English voice-over |
| <a href="14_Videos/Final_Project/02_Final_Project_Short.mp4"><img src="Images/12_Videos/02_Final_Project_Short.jpg" width="300" alt="Final project, short version"></a> | [Final project, short version](14_Videos/Final_Project/02_Final_Project_Short.mp4) | The same video in about three minutes |
| <a href="14_Videos/Application/02_Application_Walkthrough.mp4"><img src="Images/12_Videos/02_Application_Walkthrough.jpg" width="300" alt="Application, step by step"></a> | [Application, step by step](14_Videos/Application/02_Application_Walkthrough.mp4) | Every page and function of the program with English voice-over: EEG, EMG, 3D hand, emergency stop, faults, exports, settings, boards (emulated), live test on the own body (emulated sensor) |
| <a href="14_Videos/Case1_Hand_Exoskeleton/01_Case1_EEG_Control.mp4"><img src="Images/12_Videos/01_Case1_EEG_Control.jpg" width="300" alt="Case 1, EEG"></a> | [Case 1, EEG](14_Videos/Case1_Hand_Exoskeleton/01_Case1_EEG_Control.mp4) | The exoskeleton follows a real EEG recording (simulation) |
| <a href="14_Videos/Case1_Hand_Exoskeleton/02_Case1_EMG_Control.mp4"><img src="Images/12_Videos/02_Case1_EMG_Control.jpg" width="300" alt="Case 1, EMG"></a> | [Case 1, EMG](14_Videos/Case1_Hand_Exoskeleton/02_Case1_EMG_Control.mp4) | The exoskeleton follows simulated muscle contractions |
| <a href="14_Videos/Case1_Hand_Exoskeleton/03_Case1_CAD_Hand_Exoskeleton.mp4"><img src="Images/12_Videos/03_Case1_CAD_Hand_Exoskeleton.jpg" width="300" alt="Case 1, CAD"></a> | [Case 1, CAD](14_Videos/Case1_Hand_Exoskeleton/03_Case1_CAD_Hand_Exoskeleton.mp4) | Glove, actuator, stroke, exploded view |
| <a href="14_Videos/Case1_Hand_Exoskeleton/04_Case1_EMG_Sensor_Unit.mp4"><img src="Images/12_Videos/04_Case1_EMG_Sensor_Unit.jpg" width="300" alt="Case 1, EMG sensor unit"></a> | [Case 1, EMG sensor unit](14_Videos/Case1_Hand_Exoskeleton/04_Case1_EMG_Sensor_Unit.mp4) | Assembly of the sensor unit on the forearm |
| <a href="14_Videos/Case2_Prosthetic_Hand/01_Case2_EEG_Control.mp4"><img src="Images/12_Videos/01_Case2_EEG_Control.jpg" width="300" alt="Case 2, EEG"></a> | [Case 2, EEG](14_Videos/Case2_Prosthetic_Hand/01_Case2_EEG_Control.mp4) | The prosthetic hand follows a real EEG recording (simulation) |
| <a href="14_Videos/Case2_Prosthetic_Hand/02_Case2_EMG_Control.mp4"><img src="Images/12_Videos/02_Case2_EMG_Control.jpg" width="300" alt="Case 2, EMG"></a> | [Case 2, EMG](14_Videos/Case2_Prosthetic_Hand/02_Case2_EMG_Control.mp4) | The prosthetic hand follows simulated muscle contractions |
| <a href="14_Videos/Case2_Prosthetic_Hand/03_Case2_CAD_Prosthetic_Hand.mp4"><img src="Images/12_Videos/03_Case2_CAD_Prosthetic_Hand.jpg" width="300" alt="Case 2, CAD"></a> | [Case 2, CAD](14_Videos/Case2_Prosthetic_Hand/03_Case2_CAD_Prosthetic_Hand.mp4) | Turntable, mechanism, exploded view |
| <a href="14_Videos/Case2_Prosthetic_Hand/04_Case2_EMG_Sensor_Unit.mp4"><img src="Images/12_Videos/04_Case2_EMG_Sensor_Unit.jpg" width="300" alt="Case 2, EMG sensor unit"></a> | [Case 2, EMG sensor unit](14_Videos/Case2_Prosthetic_Hand/04_Case2_EMG_Sensor_Unit.mp4) | Assembly of the sensor unit in the socket |
| <a href="14_Videos/Application/01_Application_Screen_Recording.mp4"><img src="Images/12_Videos/01_Application_Screen_Recording.jpg" width="300" alt="Application, uncut"></a> | [Application, uncut](14_Videos/Application/01_Application_Screen_Recording.mp4) | Screen recording of the running program without voice; the board in it is an emulator |
| <a href="14_Videos/Hardware_Simulation/01_Analog_Frontend_Simulation.mp4"><img src="Images/12_Videos/01_Analog_Frontend_Simulation.jpg" width="300" alt="EEG front end"></a> | [EEG front end](14_Videos/Hardware_Simulation/01_Analog_Frontend_Simulation.mp4) | Signals at the stages of the analog front end (simulation) |

## 19. Key results

| Item | Case 1: exoskeleton | Case 2: prosthetic hand |
|---|---|---|
| EEG data (shared) | 19 usable recordings, 41 min, 2,306 windows | the same |
| Classifier (shared) | 98.4 % agreement with the pseudo-labels, whole recordings held out (majority baseline 80.4 %) | the same |
| Close command to contact | 4.23 s | 0.60 s |
| Peak fingertip force with EEG (limit) | 2.94 N (3 N) | 6.85 N (7 N) |
| Smallest reliable contraction (EMG, simulated) | 30 % | 25 % |
| Tired muscle: EMG alone / EEG + EMG | 9.2 s / 20.0 s | 12.4 s / 22.5 s |
| Release after the E-STOP | 1.72 s | 0.36 s |
| Safety checks passed | 22 of 22 | 22 of 22 |
| OpenSim | Muscle gives 34 % and the exoskeleton 66 % of the grip | Elbow torque 2.29 N·m against 2.91 N·m for the natural arm |

The full documentation is in the [technical report](12_Report/Technical_Report/Technical_Report.pdf) and, in short form, in the [IEEE-format paper](12_Report/IEEE_Paper/IEEE_Paper.pdf).

## 20. Getting started

**Windows, without installation:** open [`Application`](Application), download `Application.exe` (83 MB) and double-click it.

**From the source** (Windows, Linux or macOS, Python 3.10 or newer):

```bash
git clone https://github.com/pikachu8240/EEG-EMG-Hand-Exoskeleton-and-Prosthetic-Hand.git
cd EEG-EMG-Hand-Exoskeleton-and-Prosthetic-Hand
pip install -r 08_GUI/software/requirements.txt
python 08_GUI/start_application.py
```

Keep the folder structure unchanged, because the application loads the model, the CAD pictures, the recordings and the results from it.

| Part | How to run it |
|---|---|
| Boards | Connect the board and use **Install** in the application, or open an `.ino` file of `Codes` in the Arduino IDE (see [Section 7](#7-boards-and-programs)) |
| MATLAB or Octave | Open one of the four `.m` files in `04_MATLAB` and press Run |
| OpenSim | Open the `.osim` model and load the `.mot` motion of the same folder in the OpenSim program |
| CAD | Open the SolidWorks or STEP files in `03_CAD_SolidWorks`; print the STL files |
| Unit tests | `pip install pytest`, then `python -m pytest 08_GUI/tests -q` |
| Whole application without a user | `Application.exe --self-test OUTPUT_FOLDER` or `python 08_GUI/start_application.py --self-test OUTPUT_FOLDER` |
| Tests of the board programs on a PC | `python -m pytest Codes/Test_on_PC -q` (needs `g++`) |
| Build the program again | See [`08_GUI/build/README_BUILD.txt`](08_GUI/build/README_BUILD.txt) |

## 21. Limitations

- **Only the EEG acquisition hardware and its recordings are real.** The EMG signal, both devices and all muscle results are simulations. No patient or healthy user tested anything.
- The recordings carry no ground-truth labels, so the accuracy measures self-consistency and not the validity of the decoded state. Part of the cluster structure follows mains interference and session effects.
- The new boards were not built or connected. The programs of the ESP32, Uno, Nano and Mega were tested on a PC and in emulators only.
- `Application.exe` passed an automatic test on Windows, but it is not digitally signed, so Windows shows a warning at the first start.
- The EMG sensor units exist only as CAD. They were not printed, and the fit on a real forearm was not checked.
- HERO was built and tested by its authors with one healthy volunteer, not by us.
- The prosthetic hand exists only as CAD. Its actuator type, the stiffness of hand and object, and the remaining muscle strength are assumptions.
- On a very stiff object, both devices exceed their force limit slightly for a short time (3.1 N instead of 3 N, 7.4 N instead of 7 N in simulation).
- The fingertip force comes from the model. Real force-sensing resistors are less accurate, drift, and need calibration.
- The OpenSim models are simplified and not validated against a person.
- The MATLAB code was run in GNU Octave only, and the added CAD parts were not opened in SolidWorks.
- A real device needs electrical isolation, a hardware E-STOP, medical supervision and ethical approval. This is **not a medical device**.

## 22. Related work: does a project like this already exist?

Yes, parts of it do. EEG-controlled robotic hands and EEG-driven rehabilitation devices are an active field, from student builds to an FDA-cleared product. This section says what exists, based on the sources below (checked in December 2026 from their abstracts or publisher pages; the search was not a systematic review), and where this project stands.

| Kind | Work | What it does | How it relates to this project |
|---|---|---|---|
| Low-cost build | [Araujo et al., Front. Neurosci. 2021](https://doi.org/10.3389/fnins.2021.661569) [[15]](Documentation_MD/REFERENCES.md#ref-15) | HERO: textile-printed hand exoskeleton for about US$ 125, controlled by 16-electrode motor-imagery EEG (91.5 % accuracy, one healthy volunteer) | **The device of our Case 1.** We add an EMG channel, the fusion, a watchdog, E-STOP and force limit, and the muscle analysis |
| Low-cost build | [Cutipa-Puma et al., HardwareX 2023](https://doi.org/10.1016/j.ohx.2023.e00439) [[36]](Documentation_MD/REFERENCES.md#ref-36) | Low-cost transradial hand prosthesis controlled by EEG signals, with an apparent haptic sense | Same idea as our Case 2, and a built hand. Our work adds EMG, a supervisor, force control and a muscle analysis, but only in simulation |
| Low-cost build | [BIONIX, arXiv 2025](https://arxiv.org/abs/2512.16929) [[37]](Documentation_MD/REFERENCES.md#ref-37) | NeuroSky headset (blink detection) opens or closes the fingers; an EMG channel moves the elbow; about USD 240 in parts | Uses each signal for a different movement; we combine both signals for the same grasp |
| Student model | [Ruşanu et al., IEEE EHB 2019](https://doi.org/10.1109/EHB47216.2019.8970050) [[38]](Documentation_MD/REFERENCES.md#ref-38) | Voluntary eye blinks from a NeuroSky Mindwave Mobile headset move four fingers of a robotic hand (Arduino Uno, LabVIEW) | Closest in spirit to a course project. It uses blink artefacts; we use the spectral state of the EEG |
| Low-cost build | [Torad et al., IJISD 2024](references/Torad_2024_Brain_Controlled_Robotic_Arm_Using_EEG_IJISD.pdf) | Brain-controlled robotic arm using EEG (kept in this repository as additional reading) | See the [comparison](Documentation_MD/RELATED_PAPERS.md) |
| Clinical trial | [Frolov et al., Front. Neurosci. 2017](https://doi.org/10.3389/fnins.2017.00400) [[39]](Documentation_MD/REFERENCES.md#ref-39) | Randomised multicentre trial, 74 stroke patients, motor-imagery BCI with a hand exoskeleton, 10 sessions; the BCI group improved the ARAT grasp score | Evidence that EEG-driven hand devices can help after stroke. Our system is not clinically tested |
| Clinical pilot | [Bundy et al., Stroke 2017](https://doi.org/10.1161/STROKEAHA.116.016304) [[40]](Documentation_MD/REFERENCES.md#ref-40) | 10 chronic stroke patients used a contralesional BCI exoskeleton at home for 12 weeks; mean gain of 6.2 ARAT points | Same remark |
| Product | [Neurolutions IpsiHand, FDA De Novo DEN200046](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN200046.pdf) [[35]](Documentation_MD/REFERENCES.md#ref-35) | EEG-driven upper-extremity powered exerciser, cleared on 23 April 2021 | Shows the regulatory path of such a device and its multi-electrode approach |
| Products | g.tec recoveriX, Myomo MyoPro, Neofect Smart Glove | EEG-based neurorehabilitation, EMG-controlled arm brace, sensor glove | Mentioned in the report as the commercial landscape |

### Published devices compared with the two cases

| Case | Work | Signal | Tested with | Main result |
|---|---|---|---|---|
| 1 | Li et al. 2021 [[26]](Documentation_MD/REFERENCES.md#ref-26) | EMG, classifier | 5 healthy persons | About 80 % online accuracy in 3 of 5 |
| 1 | Nam et al. 2022 [[27]](Documentation_MD/REFERENCES.md#ref-27) | EMG with stimulation | 15 stroke patients | Better motor function after 20 sessions |
| 1 | Yoo et al. 2019 [[29]](Documentation_MD/REFERENCES.md#ref-29) | EMG amplitude | 10 persons with spinal cord injury | Better hand function test |
| 2 | "Federica" hand 2021 [[31]](Documentation_MD/REFERENCES.md#ref-31) | Muscle force sensor | Bench test | Closes in about 0.5 s, 8.8 N, below US$ 100 |
| 2 | Shinde et al. 2026 [[32]](Documentation_MD/REFERENCES.md#ref-32) | EMG, one MyoWare sensor | 10 able-bodied persons | 68.7 % for three gestures, 285 ms delay |
| 2 | Gu et al. 2023 [[33]](Documentation_MD/REFERENCES.md#ref-33) | EMG with tactile feedback | 2 amputees | 292 g hand, daily-life tasks |
| 2 | Maibam et al. 2024 [[34]](Documentation_MD/REFERENCES.md#ref-34) | EEG, 15 of 32 electrodes | 10 healthy persons | 94.4 % for grasp and open |
| 1, 2 | **This project** | EEG (one channel), EMG or both | No user, simulation | Contact in 4.2 s and 0.6 s, 44 of 44 safety checks |

These papers gave three ideas for the next version: weights of the fusion that change when the muscle tires [[22]](Documentation_MD/REFERENCES.md#ref-22), the comparison of the EMG level with a measured grip force [[42]](Documentation_MD/REFERENCES.md#ref-42), and a standard hand function test when a device is built.

### Where this project stands

- The low-cost builds report a working demonstration, which this project does not have for its devices. From their abstracts, none describes a supervisor with a watchdog and E-STOP, a list of safety checks with simulated values, or a musculoskeletal analysis. This project adds these, in simulation.
- The combination of EEG and EMG is known from the literature [[14]](Documentation_MD/REFERENCES.md#ref-14); here it is applied to a weak hand and to an amputated hand with the same software.
- The clinical work uses motor imagery with many electrodes and weeks of training. This project uses **one** channel and a coarse attention state, so its accuracy cannot be compared with those studies.

### Next steps

1. Connect a real board, compare it with the emulator, and record labelled EEG sessions at 250 samples per second.
2. Buy one EMG sensor and replace the assumed EMG values by measured ones.
3. Print the EMG sensor unit, the HERO glove and one actuator, and measure force and speed.
4. Print one finger of the prosthetic hand with a soft fingertip, and repeat the safety checks on it.

## 23. References

All references are listed with names and links in **[REFERENCES.md](Documentation_MD/REFERENCES.md)**. The numbers [1] to [68] are the same as in the technical report. A related paper is kept in [`references`](references) with a [comparison to this work](Documentation_MD/RELATED_PAPERS.md).

## 24. Authors and supervision

- **Prepared by:** Ahmed Essam Yahia Hallawa · [LinkedIn](https://www.linkedin.com/in/ahmedhallawa82)
- **Supervisor:** Dr. Muhammed Gaafar
- Department of Mechatronics Engineering, Faculty of Engineering, Benha University
- Course: Biomechatronics (MAM 433)

## 25. License

The code, the text and the figures of this project are released under the [MIT License](LICENSE). Copyright (c) 2026 Ahmed Essam Yahia Hallawa. The software is an academic prototype, provided as is.

**Not covered by the MIT License:**

- The HERO CAD files and the pictures made from them (`03_CAD_SolidWorks/Case1_Hand_Exoskeleton`): R. S. Araujo and co-authors, **CC BY-NC-SA 4.0**. Give credit, no commercial use, share adaptations under the same licence.
- Papers in [`references`](references): property of their publishers and authors.
