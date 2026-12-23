<div align="center">

# EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand

**A safety-supervised biomechatronic system: brain and muscle signals, one control chain, two hand devices**

Benha University · Faculty of Engineering · Department of Mechatronics Engineering · Biomechatronics (MAM 433)

![License](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.10%2B-green) ![MATLAB](https://img.shields.io/badge/MATLAB%2FOctave-scripts-orange) ![ESP32](https://img.shields.io/badge/ESP32-firmware-red) ![OpenSim](https://img.shields.io/badge/OpenSim-models-purple) ![Status](https://img.shields.io/badge/status-academic%20prototype-lightgrey) [![Downloads](https://img.shields.io/github/downloads/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/total?label=Application.exe%20downloads)](https://github.com/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/releases)

<a href="docs/images/concept/project_idea.jpg"><img src="docs/images/concept/project_idea.gif" alt="From a thought to a grip: EEG and EMG signals, front end, intent, safety and PID, hand exoskeleton (Case 1) and prosthetic hand (Case 2)" width="1000"></a>

<sub>Click the picture for the full-resolution version.</sub>

</div>

---

## Contents

1. [The idea in one picture](#1-the-idea-in-one-picture)
2. [The problem and the two cases](#2-the-problem-and-the-two-cases)
3. [How the system works, step by step](#3-how-the-system-works-step-by-step)
4. [What is real and what is simulated](#4-what-is-real-and-what-is-simulated)
5. [Repository map](#5-repository-map)
6. [Hardware and EEG acquisition](#6-hardware-and-eeg-acquisition)
7. [ESP32 board and programs](#7-esp32-board-and-programs)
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

Many people cannot use one hand: after a stroke the hand is often weak or stiff [[2]](docs/REFERENCES.md#ref-2) [[3]](docs/REFERENCES.md#ref-3), and after an amputation it is missing [[6]](docs/REFERENCES.md#ref-6) [[7]](docs/REFERENCES.md#ref-7). Assistive hands exist, but they are expensive or depend on a single signal. This project studies one low-cost control chain that listens to the brain and to the muscles, and applies it to both users.

| | **Case 1: hand exoskeleton** | **Case 2: prosthetic hand** |
|---|---|---|
| User | Has the hand but cannot close or open it reliably, for example after a stroke | Amputation through the forearm |
| Device | HERO, an open design printed on textile [[15]](docs/REFERENCES.md#ref-15) [[16]](docs/REFERENCES.md#ref-16) | Five-finger hand with a socket |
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
| Status here | **Real** hardware and recordings | **Simulated**, sensor data from the MyoWare 2.0 guide [[17]](docs/REFERENCES.md#ref-17) |

With both signals, the muscle starts the grasp and either signal keeps it. When the muscle became tired in the simulation, this held the object about **twice as long** as EMG alone (20.0 s against 9.2 s in Case 1, 22.5 s against 12.4 s in Case 2).

## 3. How the system works, step by step

1. **Electrodes.** The forehead gives a few tens of microvolts of EEG; the forearm gives up to about half a millivolt of EMG.
2. **Front end.** AD620 and TL072 amplify and filter the EEG. The EMG sensor does the same for the muscle and delivers its envelope.
3. **Conversion.** An ADS1115 converter and an **ESP32** digitise the signals. (The existing recordings were made with an Arduino.)
4. **Decision from EEG.** Every second, a window of 3 s gives 13 features and one state: *Focused*, *Relaxed* or *Sleepy*.
5. **Decision from EMG.** The envelope is scaled between rest and maximum contraction. Above 20 % for 0.25 s means *close*; below 12 % means *open*.
6. **Supervisor.** It accepts an EEG state only after three equal windows with a confidence of at least 0.5, combines both signals, and opens the hand after any fault.
7. **PID control.** One controller per actuator follows a smooth reference, slows down at the first contact and stops at the fingertip force limit.

Steps 4 to 7 run on the ESP32 itself, or on the computer in the simulation.

| Command | EEG | EMG | Hand |
|---|---|---|---|
| Close | Focused | Contraction above 20 % | Closes and holds, force limited |
| Open | Relaxed | Below 12 % | Opens |
| Safe | Sleepy, or no data for 2.5 s | Electrode off or cable cut | Opens |
| E-STOP | any | any | Opens and stays open |

## 4. What is real and what is simulated

| Part | Status | Evidence |
|---|---|---|
| EEG acquisition (electrodes, AD620, TL072, ADS1115; Arduino for the recordings) | **Built and tested by the team** | Photographs, oscilloscope tests, 21 recordings of 2 December 2026 (19 usable) |
| EEG processing and classifier | Software, run on the real recordings | Pseudo-labels from k-means, so accuracy is self-consistency |
| EMG channel | **Simulated**; no EMG was recorded and no sensor was bought | Published sensor values |
| ESP32 board | **Designed, not built** | Circuit drawings, pin table, parts list |
| ESP32 programs | Compiled for the ESP32 and tested on a PC with the simulated hands, **not on a board** | 20 automatic tests |
| Supervisor and PID | Software with a simulated plant | 44 scripted safety checks, 50 unit tests |
| Hand exoskeleton (Case 1) | Published open design of other authors; simulated here, not printed by us | CAD files and paper of HERO |
| Prosthetic hand (Case 2) | CAD assembly plus a new socket and EMG pod; simulated, not printed, no stress analysis | STEP, STL, drawings, renders |
| MATLAB and OpenSim | MATLAB code run in GNU Octave, not in MATLAB itself; OpenSim 4.6 was run | Scripts and result files |

## 5. Repository map

Which folders belong to which case is listed in **[CASES_MAP.md](CASES_MAP.md)**.

| Folder | Contents |
|---|---|
| [`01_Hardware`](01_Hardware) | Proteus circuit of the EEG front end and the ESP32 board for both cases |
| [`02_Test_Pictures`](02_Test_Pictures) | Photos of the real bench set-up |
| [`03_CAD_SolidWorks`](03_CAD_SolidWorks) | CAD of both devices: original files, STEP, STL, drawings, images |
| [`04_MATLAB`](04_MATLAB) | One single-file program per case and signal, with its results |
| [`06_OpenSim`](06_OpenSim) | Musculoskeletal models per case and signal, with motions and results |
| [`08_GUI`](08_GUI) | Desktop application, the `eegbio` Python package, trained model, tests, EXE build kit |
| [`09_Data`](09_Data) | Raw and processed EEG recordings |
| [`10_Mechatronics_Simulation`](10_Mechatronics_Simulation) | Closed-loop runs and the safety checks |
| [`11_Results`](11_Results) | All result figures |
| [`12_Report`](12_Report) | Technical report and IEEE-format paper (PDF and DOCX) |
| [`13_Presentation`](13_Presentation) | Presentation (PPTX and PDF) |
| [`14_Videos`](14_Videos) | Videos |
| [`Codes`](Codes) | ESP32 programs, one per case and signal, and their tests on a PC |
| [`Application`](Application) | How to download and start the Windows program |
| [`docs`](docs) | Mathematical model, references, README pictures, sample outputs of the application |
| [`references`](references) | Related paper |

| If you want to... | Start here |
|---|---|
| Understand the idea in five minutes | Sections 1 to 4, then the [videos](#18-videos) |
| Try the software | [Getting started](#20-getting-started) |
| Check the engineering | [Mathematical model](docs/MATHEMATICAL_MODEL.md) and the [technical report](12_Report/Technical_Report.pdf) |
| Program the ESP32 | [ESP32 board and programs](#7-esp32-board-and-programs) |
| See the CAD | [Case 1](#12-case-1-hand-exoskeleton), [Case 2](#13-case-2-prosthetic-hand) |
| Find the sources | [References](docs/REFERENCES.md) |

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

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/analog_stage_on_bench_card.jpg" alt="The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments." width="620"><br><sub><b>Fig. 5.</b> The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/power_supply_and_breadboard_card.jpg" alt="The analog stage next to the bench power supply that provides the dual supply rails." width="760"><br><sub><b>Fig. 6.</b> The analog stage next to the bench power supply that provides the dual supply rails.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/function_generator_10Hz_card.jpg" alt="A function generator set to 10 Hz, used as a known test input for the front end." width="760"><br><sub><b>Fig. 7.</b> A function generator set to 10 Hz, used as a known test input for the front end.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/scope_sine_input_card.jpg" alt="The oscilloscope shows the clean 10 Hz sine used as the input signal." width="620"><br><sub><b>Fig. 8.</b> The oscilloscope shows the clean 10 Hz sine used as the input signal.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/oscilloscope_sine_test_card.jpg" alt="The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen." width="760"><br><sub><b>Fig. 9.</b> The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_wiring_top_card.jpg" alt="Top view of the analog stage wiring on the breadboard." width="760"><br><sub><b>Fig. 10.</b> Top view of the analog stage wiring on the breadboard.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_arduino_ads1115_card.jpg" alt="The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards." width="760"><br><sub><b>Fig. 11.</b> The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_with_keyboard_card.jpg" alt="The same board next to the laptop that receives the serial stream." width="760"><br><sub><b>Fig. 12.</b> The same board next to the laptop that receives the serial stream.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/live_eeg_plot_card.jpg" alt="The live EEG plot on the laptop screen during a recording session." width="760"><br><sub><b>Fig. 13.</b> The live EEG plot on the laptop screen during a recording session.</sub></p>

The photographs show the real front end being tested with a known sine first and then used to record EEG.

### Circuit design and simulation

The analog front end was also simulated in Proteus ([`01_Hardware/Proteus_Circuit`](01_Hardware/Proteus_Circuit)). The schematic shows the AD620 and TL072 stages with the analysis graphs; the oscilloscope window shows four channels at different nodes of the chain.

<p align="center"><img src="01_Hardware/Proteus_Circuit/Circuit_Design.PNG" alt="Proteus schematic of the analog front end." width="860"><br><sub><b>Fig. 14.</b> Proteus schematic of the analog front end.</sub></p>

<p align="center"><img src="01_Hardware/Proteus_Circuit/Simulation.PNG" alt="Proteus digital oscilloscope during the simulation (four channels at different nodes)." width="860"><br><sub><b>Fig. 15.</b> Proteus digital oscilloscope during the simulation (four channels at different nodes).</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/03_sensing_chain.png" alt="The sensing chain from electrode to numbers." width="860"><br><sub><b>Fig. 16.</b> The sensing chain from electrode to numbers.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/04_frontend_bode.png" alt="Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference." width="860"><br><sub><b>Fig. 17.</b> Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/05_frontend_signals.png" alt="Signals at the front-end stages in simulation." width="860"><br><sub><b>Fig. 18.</b> Signals at the front-end stages in simulation.</sub></p>

### The EMG sensor (planned)

The recommended sensor is the MyoWare 2.0 [[17]](docs/REFERENCES.md#ref-17): it outputs the envelope of the muscle signal and connects to an analogue input of the ESP32. Both CAD designs reserve a place for it on the palm side of the forearm, over the finger flexors. **It was not bought or tested**; Section 10 uses its published values.

## 7. ESP32 board and programs

The recordings were made with an Arduino, which reached only 37 samples per second. The new design uses **one ESP32 board for both devices**: Case 1 needs three motor drivers, Case 2 needs five and the thumb servo. The board reads the signals, decides and controls the fingers without a computer [[37]](docs/REFERENCES.md#ref-37). **It has been designed but not built.**

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/01_Overview.png" alt="ESP32 universal board: one circuit for Case 1 and Case 2." width="860"><br><sub><b>Fig. 19.</b> ESP32 universal board: one circuit for Case 1 and Case 2.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/02_Power_and_EStop.png" alt="Power supply, battery measurement and the normally closed E-STOP." width="860"><br><sub><b>Fig. 20.</b> Power supply, battery measurement and the normally closed E-STOP.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/03_Motor_Channel.png" alt="One motor channel: DRV8871 driver with current limit and end switches." width="860"><br><sub><b>Fig. 21.</b> One motor channel: DRV8871 driver with current limit and end switches.</sub></p>

<p align="center"><img src="01_Hardware/ESP32_Universal_Board/04_Sensors.png" alt="Position, fingertip force, EEG and EMG inputs." width="860"><br><sub><b>Fig. 22.</b> Position, fingertip force, EEG and EMG inputs.</sub></p>

| Protection | How |
|---|---|
| Motor current | One resistor per driver: 2.1 A in Case 1, 0.32 A in Case 2, independent of the program |
| End of stroke | End switches in the motor line |
| Cut wire | Every healthy sensor signal stays away from 0 V and 3.3 V, and the E-STOP is normally closed |
| EEG amplifier | Two separate 9 V batteries, so no motor current flows through its ground |

The complete drawings are in [`ESP32_Universal_Board.pdf`](01_Hardware/ESP32_Universal_Board/ESP32_Universal_Board.pdf), the pin table and the parts list in [`Wiring_and_Parts.xlsx`](01_Hardware/ESP32_Universal_Board/Wiring_and_Parts.xlsx).

### The four programs

| Signal | Case 1: exoskeleton | Case 2: prosthetic hand |
|---|---|---|
| EEG | [`Case1_EEG_ESP32.ino`](Codes/Case1_Hand_Exoskeleton/EEG/Case1_EEG_ESP32/Case1_EEG_ESP32.ino) | [`Case2_EEG_ESP32.ino`](Codes/Case2_Prosthetic_Hand/EEG/Case2_EEG_ESP32/Case2_EEG_ESP32.ino) |
| EMG | [`Case1_EMG_ESP32.ino`](Codes/Case1_Hand_Exoskeleton/EMG/Case1_EMG_ESP32/Case1_EMG_ESP32.ino) | [`Case2_EMG_ESP32.ino`](Codes/Case2_Prosthetic_Hand/EMG/Case2_EMG_ESP32/Case2_EMG_ESP32.ino) |

Every program is one complete file with the numbers of its device at the top. The control loop runs at 200 Hz; the EEG is sampled at 250 Hz and the EMG at 100 Hz.

**First start of a real board**

1. Install the ESP32 boards package in the Arduino IDE, and the library *Adafruit ADS1X15* for the EEG programs.
2. Upload the program of your case and signal, and open the serial monitor at 115200 baud.
3. Test without motors first. The motors stay off until the positions are stored.
4. Move the hand to the open position and send `cal open`, then to the closed position and send `cal close`.
5. For EMG, send `cal emg` and follow the messages. Send `help` for all commands.
6. Press the E-STOP and check that the hand opens **before** anybody wears the device.

**Tests.** The programs compile for the ESP32 (at most 29 % of the program memory). The same files were compiled on a PC and connected to the simulated hands ([`Codes/Test_on_PC`](Codes/Test_on_PC)): 20 automatic tests check the features, the decisions, the force limit and the reaction to the E-STOP, a cut wire, a stuck sensor and a silent computer. They do not replace a test on a board.

## 8. Data audit and signal processing

[`09_Data`](09_Data) holds 21 raw recordings of 2 December 2026 (19 usable, 41 minutes, 2,306 windows of 3 s) in `raw_recordings` and the computed features in `processed`.

**What the audit found.**

- The effective sampling rate was **37 Hz**, limited by 9600 baud text output, not by the Arduino delay.
- At 37 Hz the 50 Hz mains interference **aliases to 13 Hz**, inside the EEG alpha and beta range.
- Voltages were printed with two decimals, giving **10 mV steps**, although one ADS1115 step is 0.125 mV.

<p align="center"><img src="11_Results/04_Data_and_Signals/data_audit.png" alt="Data audit of the recordings: sampling rate, duration and signal properties per recording." width="860"><br><sub><b>Fig. 23.</b> Data audit of the recordings: sampling rate, duration and signal properties per recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/02_spectrogram_182556.png" alt="Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference." width="860"><br><sub><b>Fig. 24.</b> Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference.</sub></p>

**Python modules** in [`08_GUI/software/eegbio`](08_GUI/software/eegbio):

| Module | Role |
|---|---|
| `io.py` | Load recordings and serial streams |
| `cleaning.py`, `preprocess.py` | Quality gate, filtering, notch and cleaning |
| `features.py` | 13 scale-free features per 3 s window (hop 1 s) |
| `states.py` | State definitions and state estimator |
| `emg.py` | Simulated EMG signal, envelope, thresholds and command |
| `controller.py` | Safety supervisor, set-point shaper and PID |
| `actuator.py`, `simulation.py` | Linear actuators, HERO cable model, linkage model, closed-loop simulation |
| `report.py` | PDF run report |
| `config.py` | Parameters |

The features are the relative band powers, the engagement index, Hjorth parameters [[31]](docs/REFERENCES.md#ref-31), zero-crossing rate and kurtosis; the power spectrum uses Welch's method [[30]](docs/REFERENCES.md#ref-30) and the engagement index follows [[29]](docs/REFERENCES.md#ref-29).

<p align="center"><img src="11_Results/04_Data_and_Signals/06_data_cleaning_examples.png" alt="Examples of data cleaning on a recording." width="860"><br><sub><b>Fig. 25.</b> Examples of data cleaning on a recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/10_cleaning_study.png" alt="Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap." width="860"><br><sub><b>Fig. 26.</b> Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap.</sub></p>

The cleaning study shows that **part of the pseudo-label structure comes from mains interference and session differences**, not only from brain state. This is why the classification result below is reported as self-consistency.

## 9. State classification

Three classes (Sleepy 1,853, Focused 303 and Relaxed 150 windows) were defined by k-means clustering because the recordings carry no ground-truth labels. A Random Forest on the 13 features reproduces them with **98.4 % accuracy** (balanced accuracy 97.5 %, macro-F1 0.966) when whole recordings are held out (5-fold GroupKFold), against 80.4 % for the majority baseline and 13.6 % for the original voltage rule.

<p align="center"><img src="11_Results/04_Data_and_Signals/01_example_windows_per_state.png" alt="Example EEG windows for each state." width="860"><br><sub><b>Fig. 27.</b> Example EEG windows for each state.</sub></p>

<p align="center"><img src="11_Results/01_Classification/00_classifier_evaluation_overview.png" alt="Classifier evaluation overview." width="860"><br><sub><b>Fig. 28.</b> Classifier evaluation overview.</sub></p>

<p align="center"><img src="11_Results/01_Classification/01_confusion_matrix_random_forest.png" alt="Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages)." width="860"><br><sub><b>Fig. 29.</b> Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages).</sub></p>

<p align="center"><img src="11_Results/01_Classification/04_feature_importance.png" alt="Feature importance: which of the 13 features the Random Forest relies on." width="860"><br><sub><b>Fig. 30.</b> Feature importance: which of the 13 features the Random Forest relies on.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/pseudo_label_by_recording.png" alt="Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect." width="860"><br><sub><b>Fig. 31.</b> Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect.</sub></p>

The trained model is in [`08_GUI/software/models`](08_GUI/software/models). The MATLAB port uses a simpler nearest-centroid classifier exported from the Python model.

## 10. EMG channel (simulated)

No EMG was recorded in this project. The signal is generated from a muscle activation, band-limited noise, mains interference and the published gain and envelope filter of the MyoWare 2.0 sensor. The user calibrates once: rest, then one maximum contraction. The normalised envelope closes the hand above 0.20 for 0.25 s and opens it below 0.12.

<p align="center"><img src="11_Results/06_EMG/01_emg_signal_chain_case1.png" alt="EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand." width="860"><br><sub><b>Fig. 32.</b> EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand.</sub></p>

| Result (simulation) | Case 1 | Case 2 |
|---|---|---|
| Contraction that is detected reliably | 30 % of the maximum | 25 % of the maximum |
| Decision delay at that level | 0.42 s | 0.58 s |
| False closings in 200 rest trials | 0 | 0 |

<p align="center"><img src="11_Results/06_EMG/02_emg_detection_case1.png" alt="Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG)." width="860"><br><sub><b>Fig. 33.</b> Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG).</sub></p>

<p align="center"><img src="11_Results/06_EMG/02_emg_detection_case2.png" alt="The same for Case 2 (simulated EMG)." width="860"><br><sub><b>Fig. 34.</b> The same for Case 2 (simulated EMG).</sub></p>

## 11. Control and safety supervisor

**Priorities of the supervisor:** E-STOP, then lost signal or watchdog, then *Sleepy*, then *close*, then *open*. Every fault gives the same response: the hand opens.

**Fusion.** The combined level is `u = 0.6 · EMG + 0.4 · EEG`. The muscle starts a grasp, and either signal keeps it. If one signal fails, the other one continues alone.

**Force limit.** At the first contact, the reference is set back to the measured position and the finger continues slowly. At 95 % of the limit (3 N in Case 1, 7 N in Case 2) the finger stops, and above 105 % it moves back. With EMG, a stronger contraction allows more force.

**Sensor faults.** A force signal outside the possible range, or an actuator that gets voltage but does not move, is a fault: the hand opens without using the sensors and stays open until the E-STOP is pressed and released.

<p align="center"><img src="11_Results/02_Control/02_step_response.png" alt="Closing without an object: reference and position of the middle-finger actuator of both devices." width="860"><br><sub><b>Fig. 35.</b> Closing without an object: reference and position of the middle-finger actuator of both devices.</sub></p>

<p align="center"><img src="11_Results/02_Control/03_gain_robustness.png" alt="Robustness to the PID gains: tracking error and peak fingertip force." width="860"><br><sub><b>Fig. 36.</b> Robustness to the PID gains: tracking error and peak fingertip force.</sub></p>

### Safety verification

Twenty-two checks were run for each device ([`run_simulations.py`](10_Mechatronics_Simulation/run_simulations.py), [`safety_checks.csv`](10_Mechatronics_Simulation/safety_checks.csv)). **All 44 passed, in simulation.**

<p align="center"><img src="11_Results/03_Safety/01_safety_table.png" alt="Safety checks of both devices with the measured values." width="860"><br><sub><b>Fig. 37.</b> Safety checks of both devices with the measured values.</sub></p>

<p align="center"><img src="11_Results/03_Safety/02_safety_scenarios.png" alt="E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time." width="860"><br><sub><b>Fig. 38.</b> E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time.</sub></p>

**Stiff objects.** An object five times stiffer than the design value is the hardest test. An earlier version of the controller reached 20.7 N with the prosthetic hand; the slow approach after the contact reduces this to **7.4 N** (3.1 N with the exoskeleton). On a real board, the current limit of the motor driver is a second barrier.

**What the checks do not show.** They prove that the logic is complete, not that a device is safe. They must be repeated on the real hardware before a person uses it. A force sensor that reads too low cannot be detected, so the sensors must be calibrated regularly.

## 12. Case 1: hand exoskeleton

The device is **HERO** (*Hand Exoskeleton for Rehabilitation Objectives*) by Araujo and co-authors [[15]](docs/REFERENCES.md#ref-15). It is a complete, published and tested design for the intended users, its CAD files are open [[16]](docs/REFERENCES.md#ref-16), and its cables keep the heavy parts away from the weak hand. **The mechanical design and the CAD files are the work of its authors**; the control, the EMG channel, the simulations and the muscle analysis were made in this project.

> **Licence of the CAD files:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 (CC BY-NC-SA 4.0), [Thingiverse thing 4819739](https://www.thingiverse.com/thing:4819739). They are not covered by the MIT licence of this repository.

| Property | Value (published by the authors) |
|---|---|
| Glove | PLA parts printed on two layers of tulle fabric, about 102 g on the hand |
| Actuators | Three: index + little (50 mm stroke), middle + ring (60 mm), thumb (40 mm) |
| Drive | 6 V DC gear motor, M6 × 1 screw, up to 81.9 N at 12 V |
| Force that reaches the glove | 62 % (friction of the cable over 180° of bend) |
| Actuators and electronics | About 1.4 kg, worn on the leg |
| Material cost | About US$ 125 |

The files were sorted and given English names; the geometry of HERO was not changed. SolidWorks originals, STEP, STL, assemblies and drawings are in [`03_CAD_SolidWorks/Case1_Hand_Exoskeleton`](03_CAD_SolidWorks/Case1_Hand_Exoskeleton). The EMG pod is an addition of this project.

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/04_authors_photos.png" alt="HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 39.</b> HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/02_top_view.png" alt="HERO glove before mounting, with the function of each group of parts (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 40.</b> HERO glove before mounting, with the function of each group of parts (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/03_actuator.png" alt="One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="760"><br><sub><b>Fig. 41.</b> One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/08_actuator_exploded.png" alt="The actuator in exploded view." width="760"><br><sub><b>Fig. 42.</b> The actuator in exploded view.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/09_actuator_stroke.png" alt="The actuator pushes the cable to bend the finger and pulls it to open the hand." width="760"><br><sub><b>Fig. 43.</b> The actuator pushes the cable to bend the finger and pulls it to open the hand.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/10_complete_system.png" alt="Complete system: glove, Bowden cables and three actuators." width="760"><br><sub><b>Fig. 44.</b> Complete system: glove, Bowden cables and three actuators.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/05_worn_grasp.png" alt="The glove closes the hand on a cylinder of 40 mm (render; the pose comes from the simulation)." width="760"><br><sub><b>Fig. 45.</b> The glove closes the hand on a cylinder of 40 mm (render; the pose comes from the simulation).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/07_palm_side_EMG.png" alt="Palm side: the EMG pod added in this project (orange) over the finger flexors." width="620"><br><sub><b>Fig. 46.</b> Palm side: the EMG pod added in this project (orange) over the finger flexors.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/../Drawings/D1_Glove.png" alt="Drawing D1: glove." width="860"><br><sub><b>Fig. 47.</b> Drawing D1: glove.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/../Drawings/D2_Actuator.png" alt="Drawing D2: actuator." width="860"><br><sub><b>Fig. 48.</b> Drawing D2: actuator.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/../Drawings/D3_BOM_Mass.png" alt="Drawing D3: parts list." width="860"><br><sub><b>Fig. 49.</b> Drawing D3: parts list.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/01_mechanics.png" alt="Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose." width="860"><br><sub><b>Fig. 50.</b> Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose.</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/02_closed_loop_eeg.png" alt="Case 1 driven by the real EEG recording 182556 (simulated exoskeleton)." width="860"><br><sub><b>Fig. 51.</b> Case 1 driven by the real EEG recording 182556 (simulated exoskeleton).</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/03_closed_loop_emg.png" alt="Case 1 driven by simulated EMG: three contractions of different strength." width="860"><br><sub><b>Fig. 52.</b> Case 1 driven by simulated EMG: three contractions of different strength.</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/04_eeg_emg_fusion.png" alt="Case 1 with a tired muscle: EMG alone opens after 9.2 s, EEG and EMG together hold for 20.0 s." width="860"><br><sub><b>Fig. 53.</b> Case 1 with a tired muscle: EMG alone opens after 9.2 s, EEG and EMG together hold for 20.0 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 4.23 s | 4.23 s |
| Mean / peak fingertip force | 2.61 / 2.94 N | 1.26 / 2.94 N |
| Peak actuator force (limit 81.9 N) | 78.4 N | 78.4 N |
| Release after the E-STOP | 1.72 s | 1.83 s |

## 13. Case 2: prosthetic hand

The hand is a CAD assembly of 49 parts ([`Assem1.STEP`](03_CAD_SolidWorks/Case2_Prosthetic_Hand/Original_Assembly/Assem1.STEP)). Its geometry was not changed. This project separated and named the parts, worked out the mechanism from the pin positions, and added what a user with a forearm amputation needs: **a socket, an EMG pod, and a box for the battery and the electronics**.

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/01_open.png" alt="Case 2 with forearm shell, socket and electronics box, open hand." width="860"><br><sub><b>Fig. 54.</b> Case 2 with forearm shell, socket and electronics box, open hand.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/06_finger_linkage.png" alt="Finger linkage: one actuator bends three joints in a fixed relation." width="860"><br><sub><b>Fig. 55.</b> Finger linkage: one actuator bends three joints in a fixed relation.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/04_inside_actuators.png" alt="View into the palm: five linear actuators and the thumb servo." width="860"><br><sub><b>Fig. 56.</b> View into the palm: five linear actuators and the thumb servo.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/07_thumb_opposition.png" alt="The servo turns the thumb by about 50° into opposition." width="860"><br><sub><b>Fig. 57.</b> The servo turns the thumb by about 50° into opposition.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/03_palm_side_EMG.png" alt="Palm side with the EMG pod (orange lid) over the residual finger flexors." width="860"><br><sub><b>Fig. 58.</b> Palm side with the EMG pod (orange lid) over the residual finger flexors.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/05_exploded.png" alt="Exploded view." width="860"><br><sub><b>Fig. 59.</b> Exploded view.</sub></p>

| Property | Value |
|---|---|
| Length / palm width | 427 mm (129 mm socket) / 82 mm |
| Mass | About 763 g with the socket, about 500 g without it (estimate, solid PLA) |
| Actuators | 5 linear actuators, 20 mm stroke, up to 45 N; PQ12 type **assumed** from shape and size [[36]](docs/REFERENCES.md#ref-36) |
| Highest fingertip force | 19 to 26 N for the fingers, 8.3 N for the thumb |
| Files | 59 parts as STEP and STL, two assemblies (open, grasp), four drawing sheets |

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D1_Overall.png" alt="Drawing D1: overall dimensions." width="860"><br><sub><b>Fig. 60.</b> Drawing D1: overall dimensions.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D2_Finger_Linkage.png" alt="Drawing D2: pin distances of every finger and joint angles of the index finger." width="860"><br><sub><b>Fig. 61.</b> Drawing D2: pin distances of every finger and joint angles of the index finger.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D3_Section_EMG.png" alt="Drawing D3: section through the socket at the EMG site." width="860"><br><sub><b>Fig. 62.</b> Drawing D3: section through the socket at the EMG site.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D4_BOM_Mass.png" alt="Drawing D4: parts list and mass estimate." width="860"><br><sub><b>Fig. 63.</b> Drawing D4: parts list and mass estimate.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/01_mechanics.png" alt="Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force." width="860"><br><sub><b>Fig. 64.</b> Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force.</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/02_closed_loop_eeg.png" alt="Case 2 driven by the real EEG recording 182556 (simulated hand)." width="860"><br><sub><b>Fig. 65.</b> Case 2 driven by the real EEG recording 182556 (simulated hand).</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/03_closed_loop_emg.png" alt="Case 2 driven by simulated EMG of the residual forearm." width="860"><br><sub><b>Fig. 66.</b> Case 2 driven by simulated EMG of the residual forearm.</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/04_eeg_emg_fusion.png" alt="Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.5 s." width="860"><br><sub><b>Fig. 67.</b> Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.5 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 0.60 s | 0.60 s |
| Mean / peak fingertip force | 6.52 / 6.85 N | 3.99 / 6.86 N |
| Peak rod force (limit 45 N) | 39.5 N | 39.5 N |
| Release after the E-STOP | 0.36 s | 0.36 s |

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/05_multichannel_eeg.png" alt="Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected." width="860"><br><sub><b>Fig. 68.</b> Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected.</sub></p>

## 14. Mathematical model

All equations, with symbols and numbers, are in **[docs/MATHEMATICAL_MODEL.md](docs/MATHEMATICAL_MODEL.md)**. The main relations are:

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
| [`Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m) | Reads a real EEG recording and moves the exoskeleton |
| [`Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m) | Generates the EMG, detects contractions and moves the exoskeleton |
| [`Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m`](04_MATLAB/Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m) | Reads a real EEG recording and moves the prosthetic hand |
| [`Case2_Prosthetic_Hand/EMG/case2_hand_emg.m`](04_MATLAB/Case2_Prosthetic_Hand/EMG/case2_hand_emg.m) | EMG of the residual forearm and the prosthetic hand |

The code uses no toolboxes. It was run in **GNU Octave**, not in MATLAB itself; the results agree with the Python simulation within 0.1 s and 0.1 N.

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/01_eeg_signal_and_states.png" alt="MATLAB, EEG: real recording 182556, decided states and spectra." width="860"><br><sub><b>Fig. 69.</b> MATLAB, EEG: real recording 182556, decided states and spectra.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/04_closed_loop_recording.png" alt="MATLAB, Case 1 with EEG: closed loop on the recording." width="860"><br><sub><b>Fig. 70.</b> MATLAB, Case 1 with EEG: closed loop on the recording.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 1 with EMG: closed loop." width="860"><br><sub><b>Fig. 71.</b> MATLAB, Case 1 with EMG: closed loop.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/03_hand_mechanics.png" alt="MATLAB, Case 2: mechanics of the hand." width="860"><br><sub><b>Fig. 72.</b> MATLAB, Case 2: mechanics of the hand.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/05_safety_test.png" alt="MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog." width="860"><br><sub><b>Fig. 73.</b> MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 2 with EMG: closed loop." width="860"><br><sub><b>Fig. 74.</b> MATLAB, Case 2 with EMG: closed loop.</sub></p>

## 16. OpenSim musculoskeletal models

OpenSim [[40]](docs/REFERENCES.md#ref-40) [[41]](docs/REFERENCES.md#ref-41) answers what the control model cannot: what do the muscles have to do? The four studies follow the same folders, each with the model (`.osim`), one Python script, the motion (`.mot`) and the results. All four were run with OpenSim 4.6.

### Case 1 with EEG: the hand is passive

The cables do all the work. A relaxed hand needs at most 9.0 N from the actuator. With muscle tone (spasticity), **opening** is the hard movement: 17.4, 29.1 and 57.4 N at 5, 10 and 20 % tone, all within the 81.9 N of HERO.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/results/03_hand_poses.png" alt="Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand." width="860"><br><sub><b>Fig. 75.</b> Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/results/01_cable_force_and_muscle_length.png" alt="Actuator force for different muscle tone, and fibre length during closing." width="860"><br><sub><b>Fig. 76.</b> Actuator force for different muscle tone, and fibre length during closing.</sub></p>

### Case 1 with EMG: muscle and exoskeleton share the grip

A hand with 20 % of the normal strength gives only 0.48 N at the EMG threshold; the exoskeleton raises this to up to 3.0 N. While holding, the muscle gives 34 % of the force and the exoskeleton 66 %.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/results/03_hand_poses.png" alt="Case 1 with EMG: the flexors are active (red) and the cable adds force." width="860"><br><sub><b>Fig. 77.</b> Case 1 with EMG: the flexors are active (red) and the cable adds force.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/results/02_session_emg.png" alt="Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force." width="860"><br><sub><b>Fig. 78.</b> Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force.</sub></p>

### Case 2 with EEG: carrying the prosthesis

| Situation (elbow at 90°) | Elbow torque | Highest flexor activation |
|---|---|---|
| Natural arm | 2.91 N·m | 3.7 % |
| Arm with prosthesis | 2.29 N·m | 3.6 % |
| Natural arm with 0.5 kg in the hand | 4.65 N·m | 6.1 % |
| Prosthesis with 0.5 kg in the hand | 4.03 N·m | 6.4 % |

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/results/03_arm_poses.png" alt="Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation." width="860"><br><sub><b>Fig. 79.</b> Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/results/01_elbow_load.png" alt="Elbow torque, muscle effort and moment arms with and without the prosthesis." width="860"><br><sub><b>Fig. 80.</b> Elbow torque, muscle effort and moment arms with and without the prosthesis.</sub></p>

### Case 2 with EMG: the residual muscle as a signal source

The residual flexor no longer moves a joint but can still contract: 80 N at the EMG threshold, with a shortening of only 4.9 mm at full effort. Its length changes with the elbow, so the EMG should be calibrated with the elbow bent and checked with the elbow straight.

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/results/03_arm_poses.png" alt="Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent." width="860"><br><sub><b>Fig. 81.</b> Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/results/01_residual_muscle.png" alt="Residual finger flexor: force, effect of the fixation length and of the elbow angle." width="860"><br><sub><b>Fig. 82.</b> Residual finger flexor: force, effect of the fixation length and of the elbow angle.</sub></p>

## 17. The application

[`08_GUI/start_application.py`](08_GUI/start_application.py) runs the **whole chain for both devices without any hardware** [[33]](docs/REFERENCES.md#ref-33) [[49]](docs/REFERENCES.md#ref-49) [[50]](docs/REFERENCES.md#ref-50) [[48]](docs/REFERENCES.md#ref-48). It has an English and an Arabic interface, and a light and a dark theme. It shows a 3D hand that turns with the mouse, talks to the ESP32 board and writes a PDF run report.

<p align="center"><img src="docs/images/gui/01_welcome.png" alt="Start page: one card for each device with its last session, Start and Demo." width="900"><br><sub><b>Fig. 83.</b> Start page: one card for each device with its last session, Start and Demo.</sub></p>

<p align="center"><img src="docs/images/gui/04_case2_emg.png" alt="Case 2 controlled by EMG (simulated). The slider sets the muscle contraction, and the colour of each finger shows its force." width="900"><br><sub><b>Fig. 84.</b> Case 2 controlled by EMG (simulated). The slider sets the muscle contraction, and the colour of each finger shows its force.</sub></p>

### The screen follows the signal

Only the plots and inputs of the selected signal are shown; the rest becomes larger. The red **E-STOP** stays at the same place on every page.

<p align="center"><img src="docs/images/gui/02_case1_eeg.png" alt="Case 1 controlled by EEG: a real recording is replayed." width="900"><br><sub><b>Fig. 85.</b> Case 1 controlled by EEG: a real recording is replayed.</sub></p>

<p align="center"><img src="docs/images/gui/03_case1_fusion.png" alt="Case 1 controlled by EEG and EMG together." width="900"><br><sub><b>Fig. 86.</b> Case 1 controlled by EEG and EMG together.</sub></p>

<p align="center"><img src="docs/images/gui/05_case2_estop.png" alt="Case 2 after the E-STOP: the hand is open and stays open until the button is pressed again." width="900"><br><sub><b>Fig. 87.</b> Case 2 after the E-STOP: the hand is open and stays open until the button is pressed again.</sub></p>

### Closure, pressure and force colours

| Value | Meaning |
|---|---|
| **Closure** | 0 % is the open hand, 100 % means that the fingers touch the object |
| **Pressure** | Highest fingertip force in percent of the force limit (at most 3 N in Case 1, 7 N in Case 2) |
| **Finger colour** | Green at the first contact, yellow at half of the limit, red at the limit |

<p align="center"><img src="docs/images/gui/11_hand3d.png" alt="3D view of both devices from different sides. Drag to turn, wheel to zoom, double click for the first view." width="900"><br><sub><b>Fig. 88.</b> 3D view of both devices from different sides. Drag to turn, wheel to zoom, double click for the first view.</sub></p>

### Presentation mode

F11 fills the screen with large text for an audience.

<p align="center"><img src="docs/images/gui/10_presentation.png" alt="Presentation mode." width="900"><br><sub><b>Fig. 89.</b> Presentation mode.</sub></p>

### Other pages

<p align="center"><img src="docs/images/gui/07_actuators.png" alt="Page Actuators: travel, goal, force and voltage of every motor." width="900"><br><sub><b>Fig. 90.</b> Page Actuators: travel, goal, force and voltage of every motor.</sub></p>

<p align="center"><img src="docs/images/gui/08_runs.png" alt="Page Runs: finished runs in one table and in one plot." width="900"><br><sub><b>Fig. 91.</b> Page Runs: finished runs in one table and in one plot.</sub></p>

<p align="center"><img src="docs/images/gui/09_esp32.png" alt="Page ESP32: status, calibration and test commands of the board (messages from a simulated board)." width="900"><br><sub><b>Fig. 92.</b> Page ESP32: status, calibration and test commands of the board (messages from a simulated board).</sub></p>

<p align="center"><img src="docs/images/gui/06_results.png" alt="Page Results with the result figures of the project." width="900"><br><sub><b>Fig. 93.</b> Page Results with the result figures of the project.</sub></p>

<p align="center"><img src="docs/images/gui/12_arabic_dark.png" alt="Arabic interface with the dark theme." width="900"><br><sub><b>Fig. 94.</b> Arabic interface with the dark theme.</sub></p>

### How to use it

1. Press **Start** or **Demo** on the card of the device.
2. Choose the control signal: **EEG**, **EMG** or **EEG + EMG**.
3. Choose the source: manual states, a recording, or the serial port of the ESP32.
4. Press **Start** (F5). For EMG, move the muscle slider.
5. Try the faults: **E-STOP** (Esc), *signal lost*, *electrode off*, broken force wire, stuck position sensor, weak battery. The hand opens or keeps its limit.
6. **Demo mode** (F7) plays an automatic scenario, and **Presentation** (F11) shows it full screen.
7. **Export** writes the PDF run report (Ctrl+P), Excel, CSV and PNG.

**Sample outputs** ([`docs/app_outputs`](docs/app_outputs)), produced by running the application:

| Run | Files |
|---|---|
| Case 1, real EEG recording | [PDF](docs/app_outputs/case1_eeg_recording/report.pdf) · [Excel](docs/app_outputs/case1_eeg_recording/run.xlsx) · [CSV](docs/app_outputs/case1_eeg_recording/run.csv) · [plots](docs/app_outputs/case1_eeg_recording/plots.png) · [event log](docs/app_outputs/case1_eeg_recording/console.txt) |
| Case 1, EEG + EMG demo | [PDF](docs/app_outputs/case1_eeg_emg_demo/report.pdf) · [Excel](docs/app_outputs/case1_eeg_emg_demo/run.xlsx) · [CSV](docs/app_outputs/case1_eeg_emg_demo/run.csv) · [plots](docs/app_outputs/case1_eeg_emg_demo/plots.png) · [event log](docs/app_outputs/case1_eeg_emg_demo/console.txt) |
| Case 2, real EEG recording | [PDF](docs/app_outputs/case2_eeg_recording/report.pdf) · [Excel](docs/app_outputs/case2_eeg_recording/run.xlsx) · [CSV](docs/app_outputs/case2_eeg_recording/run.csv) · [plots](docs/app_outputs/case2_eeg_recording/plots.png) · [event log](docs/app_outputs/case2_eeg_recording/console.txt) |
| Case 2, EMG demo | [PDF](docs/app_outputs/case2_emg_demo/report.pdf) · [Excel](docs/app_outputs/case2_emg_demo/run.xlsx) · [CSV](docs/app_outputs/case2_emg_demo/run.csv) · [plots](docs/app_outputs/case2_emg_demo/plots.png) · [event log](docs/app_outputs/case2_emg_demo/console.txt) |

<p align="center"><img src="docs/app_outputs/case2_eeg_recording/report_page-1.png" alt="PDF run report, page 1: identification, key results, acceptance checks and actuators." width="640"><br><sub><b>Fig. 95.</b> PDF run report, page 1: identification, key results, acceptance checks and actuators.</sub></p>

<p align="center"><img src="docs/app_outputs/case2_eeg_recording/report_page-2.png" alt="PDF run report, page 2: signals with the supervisor mode in colour." width="640"><br><sub><b>Fig. 96.</b> PDF run report, page 2: signals with the supervisor mode in colour.</sub></p>

### The Windows program

`Application.exe` is one file that contains Python, all libraries, the model, the recordings and the figures. It needs no installation: double-click it and wait 10 to 30 seconds. It is larger than the 100 MB that GitHub allows inside a repository, so it is offered on the **Releases** page; [`Application`](Application) explains the download. Windows may warn that the publisher is unknown, because the file is not signed: click *More info*, then *Run anyway*.

The workflow [`build-windows-exe.yml`](.github/workflows/build-windows-exe.yml) builds the program on a Windows machine at GitHub, and [`08_GUI/build_exe.py`](08_GUI/build_exe.py) builds it on your own computer. After the build, the workflow starts `Application.exe --self-test`, which operates both devices, the E-STOP, the presentation mode and all exports. The badge at the top counts the downloads.

## 18. Videos

Click a picture to open the video. The devices in the videos are simulations.

| Preview | Video | Content |
|---|---|---|
| <a href="14_Videos/01_Analog_Frontend_Simulation.mp4"><img src="docs/images/video_thumbs/01_Analog_Frontend_Simulation.jpg" width="300" alt="EEG front end"></a> | [EEG front end](14_Videos/01_Analog_Frontend_Simulation.mp4) | Signals at the stages of the analog front end (simulation) |
| <a href="14_Videos/02_Case1_EEG_Control.mp4"><img src="docs/images/video_thumbs/02_Case1_EEG_Control.jpg" width="300" alt="Case 1, EEG"></a> | [Case 1, EEG](14_Videos/02_Case1_EEG_Control.mp4) | The exoskeleton follows a real EEG recording |
| <a href="14_Videos/03_Case1_EMG_Control.mp4"><img src="docs/images/video_thumbs/03_Case1_EMG_Control.jpg" width="300" alt="Case 1, EMG"></a> | [Case 1, EMG](14_Videos/03_Case1_EMG_Control.mp4) | The exoskeleton follows simulated muscle contractions |
| <a href="14_Videos/04_Case1_CAD_Hand_Exoskeleton.mp4"><img src="docs/images/video_thumbs/04_Case1_CAD_Hand_Exoskeleton.jpg" width="300" alt="Case 1, CAD"></a> | [Case 1, CAD](14_Videos/04_Case1_CAD_Hand_Exoskeleton.mp4) | Glove, actuator, stroke, exploded view |
| <a href="14_Videos/05_Case2_CAD_Prosthetic_Hand.mp4"><img src="docs/images/video_thumbs/05_Case2_CAD_Prosthetic_Hand.jpg" width="300" alt="Case 2, CAD"></a> | [Case 2, CAD](14_Videos/05_Case2_CAD_Prosthetic_Hand.mp4) | Turntable, mechanism, exploded view |
| <a href="14_Videos/06_Case2_EEG_Control.mp4"><img src="docs/images/video_thumbs/06_Case2_EEG_Control.jpg" width="300" alt="Case 2, EEG"></a> | [Case 2, EEG](14_Videos/06_Case2_EEG_Control.mp4) | The prosthetic hand follows a real EEG recording |
| <a href="14_Videos/07_Case2_EMG_Control.mp4"><img src="docs/images/video_thumbs/07_Case2_EMG_Control.jpg" width="300" alt="Case 2, EMG"></a> | [Case 2, EMG](14_Videos/07_Case2_EMG_Control.mp4) | The prosthetic hand follows simulated muscle contractions |
| <a href="14_Videos/08_Application.mp4"><img src="docs/images/video_thumbs/08_Application.jpg" width="300" alt="Application"></a> | [Application](14_Videos/08_Application.mp4) | Start page, all signals, 3D hand, E-STOP and presentation mode |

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

The full documentation is in the [technical report](12_Report/Technical_Report.pdf) and, in short form, in the [IEEE-format paper](12_Report/IEEE_Paper.pdf).

## 20. Getting started

**Requirements:** Python 3.10 or newer.

```bash
git clone https://github.com/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project.git
cd Develop-EEG-Brain-Control-Gripper-Project
pip install -r 08_GUI/software/requirements.txt
python 08_GUI/start_application.py
```

Keep the folder structure unchanged, because the application loads the model, the CAD pictures, the recordings and the results from it.

| Part | How to run it |
|---|---|
| MATLAB or Octave | Open one of the four `.m` files in `04_MATLAB` and press Run |
| OpenSim | `pip install opensim matplotlib`, then run the script inside a folder of `06_OpenSim`; or open the `.osim` and `.mot` files in the OpenSim program |
| Simulation and safety checks | `python 10_Mechatronics_Simulation/run_simulations.py` |
| Unit tests | `cd 08_GUI`, then `pip install pytest` and `python -m pytest tests -q` |
| Whole application without a user | `python 08_GUI/start_application.py --self-test OUTPUT_FOLDER` |
| ESP32 | Open one of the four `.ino` files in `Codes` in the Arduino IDE (see [Section 7](#7-esp32-board-and-programs)) |
| ESP32 tests on a PC | `python -m pytest Codes/Test_on_PC -q` (needs `g++`) |

## 21. Limitations

- **Only the EEG acquisition hardware and its recordings are real.** The EMG signal, both devices and all muscle results are simulations. No patient or healthy user tested anything.
- The recordings carry no ground-truth labels, so the accuracy measures self-consistency and not the validity of the decoded state. Part of the cluster structure follows mains interference and session effects.
- The ESP32 board has not been built, and its programs were tested only on a PC.
- `Application.exe` is built automatically and still has to be tried by a person on Windows.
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
| Low-cost build | [Araujo et al., Front. Neurosci. 2021](https://doi.org/10.3389/fnins.2021.661569) [[15]](docs/REFERENCES.md#ref-15) | HERO: textile-printed hand exoskeleton for about US$ 125, controlled by 16-electrode motor-imagery EEG (91.5 % accuracy, one healthy volunteer) | **The device of our Case 1.** We add an EMG channel, the fusion, a watchdog, E-STOP and force limit, and the muscle analysis |
| Low-cost build | [Cutipa-Puma et al., HardwareX 2023](https://doi.org/10.1016/j.ohx.2023.e00439) [[24]](docs/REFERENCES.md#ref-24) | Low-cost transradial hand prosthesis controlled by EEG signals, with an apparent haptic sense | Same idea as our Case 2, and a built hand. Our work adds EMG, a supervisor, force control and a muscle analysis, but only in simulation |
| Low-cost build | [BIONIX, arXiv 2025](https://arxiv.org/abs/2512.16929) [[25]](docs/REFERENCES.md#ref-25) | NeuroSky headset (blink detection) opens or closes the fingers; an EMG channel moves the elbow; about USD 240 in parts | Uses each signal for a different movement; we combine both signals for the same grasp |
| Student model | [Ruşanu et al., IEEE EHB 2019](https://doi.org/10.1109/EHB47216.2019.8970050) [[26]](docs/REFERENCES.md#ref-26) | Voluntary eye blinks from a NeuroSky Mindwave Mobile headset move four fingers of a robotic hand (Arduino Uno, LabVIEW) | Closest in spirit to a course project. It uses blink artefacts; we use the spectral state of the EEG |
| Low-cost build | [Torad et al., IJISD 2024](references/Torad_2024_Brain_Controlled_Robotic_Arm_Using_EEG_IJISD.pdf) | Brain-controlled robotic arm using EEG (kept in this repository as additional reading) | See the [comparison](references/README.md) |
| Clinical trial | [Frolov et al., Front. Neurosci. 2017](https://doi.org/10.3389/fnins.2017.00400) [[27]](docs/REFERENCES.md#ref-27) | Randomised multicentre trial, 74 stroke patients, motor-imagery BCI with a hand exoskeleton, 10 sessions; the BCI group improved the ARAT grasp score | Evidence that EEG-driven hand devices can help after stroke. Our system is not clinically tested |
| Clinical pilot | [Bundy et al., Stroke 2017](https://doi.org/10.1161/STROKEAHA.116.016304) [[28]](docs/REFERENCES.md#ref-28) | 10 chronic stroke patients used a contralesional BCI exoskeleton at home for 12 weeks; mean gain of 6.2 ARAT points | Same remark |
| Product | [Neurolutions IpsiHand, FDA De Novo DEN200046](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN200046.pdf) [[23]](docs/REFERENCES.md#ref-23) | EEG-driven upper-extremity powered exerciser, cleared on 23 April 2021 | Shows the regulatory path of such a device and its multi-electrode approach |
| Products | g.tec recoveriX, Myomo MyoPro, Neofect Smart Glove | EEG-based neurorehabilitation, EMG-controlled arm brace, sensor glove | Mentioned in the report as the commercial landscape |

### Where this project stands

- The low-cost builds report a working demonstration, which this project does not have for its devices. From their abstracts, none describes a supervisor with a watchdog and E-STOP, a list of safety checks with simulated values, or a musculoskeletal analysis. This project adds these, in simulation.
- The combination of EEG and EMG is known from the literature [[14]](docs/REFERENCES.md#ref-14); here it is applied to a weak hand and to an amputated hand with the same software.
- The clinical work uses motor imagery with many electrodes and weeks of training. This project uses **one** channel and a coarse attention state, so its accuracy cannot be compared with those studies.

### Next steps

1. Build the ESP32 board and record labelled EEG sessions at 250 samples per second.
2. Buy one EMG sensor and replace the assumed EMG values by measured ones.
3. Print the HERO glove and one actuator, and measure force and speed.
4. Print one finger of the prosthetic hand with a soft fingertip, and repeat the safety checks on it.

## 23. References

All references are listed with names and links in **[docs/REFERENCES.md](docs/REFERENCES.md)**. The numbers [1] to [54] are the same as in the technical report. A related paper is kept in [`references`](references) with a comparison to this work.

## 24. Authors and supervision

- **Prepared by:** Ahmed Essam Yahia Hallawa
- **Supervisor:** Dr. Muhammed Gaafar
- Department of Mechatronics Engineering, Faculty of Engineering, Benha University
- Course: Biomechatronics (MAM 433)

## 25. License

The code, the text and the figures of this project are released under the [MIT License](LICENSE). Copyright (c) 2026 Ahmed Essam Yahia Hallawa. The software is an academic prototype, provided as is.

**Not covered by the MIT License:**

- The HERO CAD files and the pictures made from them (`03_CAD_SolidWorks/Case1_Hand_Exoskeleton`): R. S. Araujo and co-authors, **CC BY-NC-SA 4.0**. Give credit, no commercial use, share adaptations under the same licence.
- Papers in [`references`](references): property of their publishers and authors.
