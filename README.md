<div align="center">

# EEG and EMG Controlled Hand Exoskeleton and Prosthetic Hand

**A safety-supervised biomechatronic system: brain and muscle signals, one control chain, two hand devices**

Benha University · Faculty of Engineering · Department of Mechatronics Engineering · Biomechatronics (MAM 433)

![License](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.10%2B-green) ![MATLAB](https://img.shields.io/badge/MATLAB%2FOctave-scripts-orange) ![OpenSim](https://img.shields.io/badge/OpenSim-models-purple) ![Status](https://img.shields.io/badge/status-academic%20prototype-lightgrey) [![Downloads](https://img.shields.io/github/downloads/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/total?label=Application.exe%20downloads)](https://github.com/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/releases)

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
7. [Data audit and signal processing](#7-data-audit-and-signal-processing)
8. [State classification](#8-state-classification)
9. [EMG channel (simulated)](#9-emg-channel-simulated)
10. [Control and safety supervisor](#10-control-and-safety-supervisor)
11. [Case 1: hand exoskeleton](#11-case-1-hand-exoskeleton)
12. [Case 2: prosthetic hand](#12-case-2-prosthetic-hand)
13. [Mathematical model](#13-mathematical-model)
14. [MATLAB](#14-matlab)
15. [OpenSim musculoskeletal models](#15-opensim-musculoskeletal-models)
16. [The application](#16-the-application)
17. [Videos](#17-videos)
18. [Key results](#18-key-results)
19. [Getting started](#19-getting-started)
20. [Limitations](#20-limitations)
21. [Related work: does a project like this already exist?](#21-related-work-does-a-project-like-this-already-exist)
22. [References](#22-references)
23. [Authors and supervision](#23-authors-and-supervision)
24. [License](#24-license)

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
| Close command to contact | 4.0 s | 0.6 s |
| What the simulation shows | Slow and gentle; helps a hand with moderate muscle tone | Fast; the thumb limits the grip |

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/01_worn_open.png" alt="Case 1: the hand exoskeleton on the hand, drawn schematically from the published HERO pictures." width="760"><br><sub><b>Fig. 3.</b> Case 1: the hand exoskeleton on the hand, drawn schematically from the published HERO pictures.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/02_grasp.png" alt="Case 2: the prosthetic hand holding a cylinder of 40 mm." width="760"><br><sub><b>Fig. 4.</b> Case 2: the prosthetic hand holding a cylinder of 40 mm.</sub></p>

### Why both signals work for both users

The muscles that close the fingers are **in the forearm, not in the hand**. A person with a weak hand still has them, and a person with an amputated hand usually keeps a part of them. Both can therefore give an EMG signal.

| | EEG | EMG |
|---|---|---|
| Needs muscle activity | No | Yes, from 25 to 30 % of the maximum contraction |
| Time to a decision | About 5 s | 0.3 to 0.6 s |
| Main weakness | Slow, coarse, sensitive to interference | Tires, and electrodes can detach |
| Status here | **Real** hardware and recordings | **Simulated**, sensor data from the MyoWare 2.0 guide [[17]](docs/REFERENCES.md#ref-17) |

With both signals, the muscle starts the grasp and either signal keeps it. When the muscle became tired in the simulation, this held the object about **twice as long** as EMG alone (20.2 s against 9.4 s in Case 1, 22.6 s against 12.4 s in Case 2).

## 3. How the system works, step by step

1. **Electrodes.** The forehead gives a few tens of microvolts of EEG; the forearm gives up to about half a millivolt of EMG.
2. **Front end.** AD620 and TL072 amplify and filter the EEG. The EMG sensor does the same for the muscle and delivers its envelope.
3. **Conversion.** An ADS1115 and an Arduino digitise the signal and send it to the computer.
4. **Decision from EEG.** Every second, a window of 3 s gives 13 features and one state: *Focused*, *Relaxed* or *Sleepy*.
5. **Decision from EMG.** The envelope is scaled between rest and maximum contraction. Above 20 % for 0.25 s means *close*; below 12 % means *open*.
6. **Supervisor.** It accepts an EEG state only after three equal windows with a confidence of at least 0.5, combines both signals, and opens the hand after any fault.
7. **PID control.** One controller per actuator follows a smooth reference and never exceeds the fingertip force limit.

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
| Supervisor and PID | Software with a simulated plant | 30 scripted safety checks, 26 unit tests |
| Hand exoskeleton (Case 1) | Published open design of other authors; simulated here, not printed by us | CAD files and paper of HERO |
| Prosthetic hand (Case 2) | CAD assembly plus a new socket and EMG pod; simulated, not printed, no stress analysis | STEP, STL, drawings, renders |
| MATLAB and OpenSim | MATLAB code run in GNU Octave, not in MATLAB itself; OpenSim 4.6 was run | Scripts and result files |

## 5. Repository map

Which folders belong to which case is listed in **[CASES_MAP.md](CASES_MAP.md)**.

| Folder | Contents |
|---|---|
| [`01_Hardware`](01_Hardware) | Arduino firmware and the Proteus circuit of the EEG front end |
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
| [`Application`](Application) | How to download and start the Windows program |
| [`docs`](docs) | Mathematical model, references, README pictures, sample outputs of the application |
| [`references`](references) | Related paper |

| If you want to... | Start here |
|---|---|
| Understand the idea in five minutes | Sections 1 to 4, then the [videos](#17-videos) |
| Try the software | [Getting started](#19-getting-started) |
| Check the engineering | [Mathematical model](docs/MATHEMATICAL_MODEL.md) and the [technical report](12_Report/Technical_Report.pdf) |
| See the CAD | [Case 1](#11-case-1-hand-exoskeleton), [Case 2](#12-case-2-prosthetic-hand) |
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

### Firmware

`01_Hardware/Firmware/EEG_Acquisition_v2/EEG_Acquisition_v2.ino` fixes the faults found in the recorded data: ADS1115 in continuous mode at 250 samples per second, 115200 baud, and raw 16-bit counts so that no resolution is lost. **It has not been tested on a board yet.** Test it with the serial monitor first: about 250 lines per second should appear. Wiring: ADS1115 on I2C (A4/A5), EEG channel on A1.

### The EMG sensor (planned)

The recommended sensor is the MyoWare 2.0 [[17]](docs/REFERENCES.md#ref-17): it outputs the envelope of the muscle signal and connects to a second input of the same ADS1115. Both CAD designs reserve a place for it on the palm side of the forearm, over the finger flexors. **It was not bought or tested**; Section 9 uses its published values.

## 7. Data audit and signal processing

[`09_Data`](09_Data) holds 21 raw recordings of 2 December 2026 (19 usable, 41 minutes, 2,306 windows of 3 s) in `raw_recordings` and the computed features in `processed`.

**What the audit found.**

- The effective sampling rate was **37 Hz**, limited by 9600 baud text output, not by the Arduino delay.
- At 37 Hz the 50 Hz mains interference **aliases to 13 Hz**, inside the EEG alpha and beta range.
- Voltages were printed with two decimals, giving **10 mV steps**, although one ADS1115 step is 0.125 mV.

<p align="center"><img src="11_Results/04_Data_and_Signals/data_audit.png" alt="Data audit of the recordings: sampling rate, duration and signal properties per recording." width="860"><br><sub><b>Fig. 19.</b> Data audit of the recordings: sampling rate, duration and signal properties per recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/02_spectrogram_182556.png" alt="Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference." width="860"><br><sub><b>Fig. 20.</b> Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference.</sub></p>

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
| `config.py` | Parameters |

The features are the relative band powers, the engagement index, Hjorth parameters [[31]](docs/REFERENCES.md#ref-31), zero-crossing rate and kurtosis; the power spectrum uses Welch's method [[30]](docs/REFERENCES.md#ref-30) and the engagement index follows [[29]](docs/REFERENCES.md#ref-29).

<p align="center"><img src="11_Results/04_Data_and_Signals/06_data_cleaning_examples.png" alt="Examples of data cleaning on a recording." width="860"><br><sub><b>Fig. 21.</b> Examples of data cleaning on a recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/10_cleaning_study.png" alt="Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap." width="860"><br><sub><b>Fig. 22.</b> Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap.</sub></p>

The cleaning study shows that **part of the pseudo-label structure comes from mains interference and session differences**, not only from brain state. This is why the classification result below is reported as self-consistency.

## 8. State classification

Three classes (Sleepy 1,853, Focused 303 and Relaxed 150 windows) were defined by k-means clustering because the recordings carry no ground-truth labels. A Random Forest on the 13 features reproduces them with **98.4 % accuracy** (balanced accuracy 97.5 %, macro-F1 0.966) when whole recordings are held out (5-fold GroupKFold), against 80.4 % for the majority baseline and 13.6 % for the original voltage rule.

<p align="center"><img src="11_Results/04_Data_and_Signals/01_example_windows_per_state.png" alt="Example EEG windows for each state." width="860"><br><sub><b>Fig. 23.</b> Example EEG windows for each state.</sub></p>

<p align="center"><img src="11_Results/01_Classification/00_classifier_evaluation_overview.png" alt="Classifier evaluation overview." width="860"><br><sub><b>Fig. 24.</b> Classifier evaluation overview.</sub></p>

<p align="center"><img src="11_Results/01_Classification/01_confusion_matrix_random_forest.png" alt="Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages)." width="860"><br><sub><b>Fig. 25.</b> Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages).</sub></p>

<p align="center"><img src="11_Results/01_Classification/04_feature_importance.png" alt="Feature importance: which of the 13 features the Random Forest relies on." width="860"><br><sub><b>Fig. 26.</b> Feature importance: which of the 13 features the Random Forest relies on.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/pseudo_label_by_recording.png" alt="Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect." width="860"><br><sub><b>Fig. 27.</b> Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect.</sub></p>

The trained model is in [`08_GUI/software/models`](08_GUI/software/models). The MATLAB port uses a simpler nearest-centroid classifier exported from the Python model.

## 9. EMG channel (simulated)

No EMG was recorded in this project. The signal is generated from a muscle activation, band-limited noise, mains interference and the published gain and envelope filter of the MyoWare 2.0 sensor. The user calibrates once: rest, then one maximum contraction. The normalised envelope closes the hand above 0.20 for 0.25 s and opens it below 0.12.

<p align="center"><img src="11_Results/06_EMG/01_emg_signal_chain_case1.png" alt="EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand." width="860"><br><sub><b>Fig. 28.</b> EMG chain of Case 1 (simulated): activation, electrode signal, envelope, and the close command (shaded). A short twitch and a cable artefact do not close the hand.</sub></p>

| Result (simulation) | Case 1 | Case 2 |
|---|---|---|
| Contraction that is detected reliably | 30 % of the maximum | 25 % of the maximum |
| Decision delay at that level | 0.42 s | 0.58 s |
| False closings in 200 rest trials | 0 | 0 |

<p align="center"><img src="11_Results/06_EMG/02_emg_detection_case1.png" alt="Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG)." width="860"><br><sub><b>Fig. 29.</b> Detection rate and decision delay against the strength of the contraction, Case 1 (simulated EMG).</sub></p>

<p align="center"><img src="11_Results/06_EMG/02_emg_detection_case2.png" alt="The same for Case 2 (simulated EMG)." width="860"><br><sub><b>Fig. 30.</b> The same for Case 2 (simulated EMG).</sub></p>

## 10. Control and safety supervisor

**Priorities of the supervisor:** E-STOP, then lost signal or watchdog, then *Sleepy*, then *close*, then *open*. Every fault gives the same response: the hand opens.

**Fusion.** The combined level is `u = 0.6 · EMG + 0.4 · EEG`. The muscle starts a grasp, and either signal keeps it. If one signal fails, the other one continues alone.

**Force limit.** The reference of each actuator stops moving when its fingertip reaches the limit (3 N in Case 1, 7 N in Case 2). With EMG, a stronger contraction allows more force.

<p align="center"><img src="11_Results/02_Control/02_step_response.png" alt="Closing without an object: reference and position of the middle-finger actuator of both devices." width="860"><br><sub><b>Fig. 31.</b> Closing without an object: reference and position of the middle-finger actuator of both devices.</sub></p>

<p align="center"><img src="11_Results/02_Control/03_gain_robustness.png" alt="Robustness to the PID gains: tracking error and peak fingertip force." width="860"><br><sub><b>Fig. 32.</b> Robustness to the PID gains: tracking error and peak fingertip force.</sub></p>

### Safety verification

Fifteen checks were run for each device ([`run_simulations.py`](10_Mechatronics_Simulation/run_simulations.py), [`safety_checks.csv`](10_Mechatronics_Simulation/safety_checks.csv)). **29 of 30 passed.**

<p align="center"><img src="11_Results/03_Safety/01_safety_table.png" alt="Safety checks of both devices with the measured values." width="860"><br><sub><b>Fig. 33.</b> Safety checks of both devices with the measured values.</sub></p>

<p align="center"><img src="11_Results/03_Safety/02_safety_scenarios.png" alt="E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time." width="860"><br><sub><b>Fig. 34.</b> E-STOP, detached electrode and cut cable while the user keeps contracting the muscle: the hand opens every time.</sub></p>

**The failed check.** On an object five times stiffer than the design value, the prosthetic hand reaches a short force peak of **20.7 N** (criterion: 10.5 N). The linkage turns a small rod movement into a large fingertip movement, so the force rises faster than the controller can react. A real hand would need soft fingertip pads, a lower closing speed near the object, and a current limit in the motor driver.

## 11. Case 1: hand exoskeleton

The device is **HERO** (*Hand Exoskeleton for Rehabilitation Objectives*) by Araujo and co-authors [[15]](docs/REFERENCES.md#ref-15). It is a complete, published and tested design for the intended users, its CAD files are open [[16]](docs/REFERENCES.md#ref-16), and its cables keep the heavy parts away from the weak hand. **The mechanical design and the CAD files are the work of its authors**; the control, the EMG channel, the simulations and the muscle analysis were made in this project.

> **Licence of the CAD files:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 (CC BY-NC-SA 4.0), [Thingiverse thing 4819739](https://www.thingiverse.com/thing:4819739). They are not covered by the MIT licence of this repository.

The CAD files are available at the link above and will be added to this repository; for now the folder holds the pictures and the licence note.

| Property | Value (published by the authors) |
|---|---|
| Glove | PLA parts printed on two layers of tulle fabric, about 102 g on the hand |
| Actuators | Three: index + little (50 mm stroke), middle + ring (60 mm), thumb (40 mm) |
| Drive | 6 V DC gear motor, M6 × 1 screw, up to 81.9 N at 12 V |
| Force that reaches the glove | 62 % (friction of the cable over 180° of bend) |
| Actuators and electronics | About 1.4 kg, worn on the leg |
| Material cost | About US$ 125 |

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/04_authors_photos.png" alt="HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 35.</b> HERO on the body and on the hand: open, half closed and closed (photographs by the authors, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/02_top_view.png" alt="HERO glove before mounting: flat parts with the cable guides (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 36.</b> HERO glove before mounting: flat parts with the cable guides (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/03_actuator.png" alt="One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0)." width="620"><br><sub><b>Fig. 37.</b> One linear actuator: motor, screw, nut and guide (CAD by R. S. Araujo, CC BY-NC-SA 4.0).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/05_worn_grasp.png" alt="Schematic: the glove closes the hand on a cylinder of 40 mm." width="760"><br><sub><b>Fig. 38.</b> Schematic: the glove closes the hand on a cylinder of 40 mm.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case1_Hand_Exoskeleton/Images/07_palm_side_EMG.png" alt="Schematic, palm side: the EMG sensor added in this project (orange) over the finger flexors." width="620"><br><sub><b>Fig. 39.</b> Schematic, palm side: the EMG sensor added in this project (orange) over the finger flexors.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/01_mechanics.png" alt="Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose." width="860"><br><sub><b>Fig. 40.</b> Mechanics of the exoskeleton: pull force, force needed for free closing, joint angles and finger pose.</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/02_closed_loop_eeg.png" alt="Case 1 driven by the real EEG recording 182556 (simulated exoskeleton)." width="860"><br><sub><b>Fig. 41.</b> Case 1 driven by the real EEG recording 182556 (simulated exoskeleton).</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/03_closed_loop_emg.png" alt="Case 1 driven by simulated EMG: three contractions of different strength." width="860"><br><sub><b>Fig. 42.</b> Case 1 driven by simulated EMG: three contractions of different strength.</sub></p>

<p align="center"><img src="11_Results/07_Case1_Exoskeleton/04_eeg_emg_fusion.png" alt="Case 1 with a tired muscle: EMG alone opens after 9.4 s, EEG and EMG together hold for 20.2 s." width="860"><br><sub><b>Fig. 43.</b> Case 1 with a tired muscle: EMG alone opens after 9.4 s, EEG and EMG together hold for 20.2 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 4.0 s | about 4 s |
| Mean / peak fingertip force | 2.66 / 2.94 N | 1.55 / 2.94 N |
| Peak actuator force (limit 81.9 N) | 78.4 N | 78.4 N |
| Release after the E-STOP | 1.72 s | 1.72 s |

## 12. Case 2: prosthetic hand

The hand is a CAD assembly of 49 parts ([`Assem1.STEP`](03_CAD_SolidWorks/Case2_Prosthetic_Hand/Original_Assembly/Assem1.STEP)). Its geometry was not changed. This project separated and named the parts, worked out the mechanism from the pin positions, and added what a user with a forearm amputation needs: **a socket, an EMG pod, and a box for the battery and the electronics**.

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/01_open.png" alt="Case 2 with forearm shell, socket and electronics box, open hand." width="860"><br><sub><b>Fig. 44.</b> Case 2 with forearm shell, socket and electronics box, open hand.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/06_finger_linkage.png" alt="Finger linkage: one actuator bends three joints in a fixed relation." width="860"><br><sub><b>Fig. 45.</b> Finger linkage: one actuator bends three joints in a fixed relation.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/04_inside_actuators.png" alt="View into the palm: five linear actuators and the thumb servo." width="860"><br><sub><b>Fig. 46.</b> View into the palm: five linear actuators and the thumb servo.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/07_thumb_opposition.png" alt="The servo turns the thumb by about 50° into opposition." width="860"><br><sub><b>Fig. 47.</b> The servo turns the thumb by about 50° into opposition.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/03_palm_side_EMG.png" alt="Palm side with the EMG pod (orange lid) over the residual finger flexors." width="860"><br><sub><b>Fig. 48.</b> Palm side with the EMG pod (orange lid) over the residual finger flexors.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Images/05_exploded.png" alt="Exploded view." width="860"><br><sub><b>Fig. 49.</b> Exploded view.</sub></p>

| Property | Value |
|---|---|
| Length / palm width | 427 mm (129 mm socket) / 82 mm |
| Mass | About 763 g with the socket, about 500 g without it (estimate, solid PLA) |
| Actuators | 5 linear actuators, 20 mm stroke, up to 45 N; PQ12 type **assumed** from shape and size [[36]](docs/REFERENCES.md#ref-36) |
| Highest fingertip force | 19 to 26 N for the fingers, 8.3 N for the thumb |
| Files | 59 parts as STEP and STL, two assemblies (open, grasp), four drawing sheets |

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D1_Overall.png" alt="Drawing D1: overall dimensions." width="860"><br><sub><b>Fig. 50.</b> Drawing D1: overall dimensions.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D2_Finger_Linkage.png" alt="Drawing D2: pin distances of every finger and joint angles of the index finger." width="860"><br><sub><b>Fig. 51.</b> Drawing D2: pin distances of every finger and joint angles of the index finger.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D3_Section_EMG.png" alt="Drawing D3: section through the socket at the EMG site." width="860"><br><sub><b>Fig. 52.</b> Drawing D3: section through the socket at the EMG site.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthetic_Hand/Drawings/D4_BOM_Mass.png" alt="Drawing D4: parts list and mass estimate." width="860"><br><sub><b>Fig. 53.</b> Drawing D4: parts list and mass estimate.</sub></p>

### Simulation results

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/01_mechanics.png" alt="Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force." width="860"><br><sub><b>Fig. 54.</b> Mechanics of the prosthetic hand: linkage positions, joint angles, actuator line and highest contact force.</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/02_closed_loop_eeg.png" alt="Case 2 driven by the real EEG recording 182556 (simulated hand)." width="860"><br><sub><b>Fig. 55.</b> Case 2 driven by the real EEG recording 182556 (simulated hand).</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/03_closed_loop_emg.png" alt="Case 2 driven by simulated EMG of the residual forearm." width="860"><br><sub><b>Fig. 56.</b> Case 2 driven by simulated EMG of the residual forearm.</sub></p>

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/04_eeg_emg_fusion.png" alt="Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.6 s." width="860"><br><sub><b>Fig. 57.</b> Case 2 with a tired muscle: EMG alone opens after 12.4 s, EEG and EMG together hold for 22.6 s.</sub></p>

| Quantity | EEG (real recording) | EMG (simulated) |
|---|---|---|
| Close command to contact | 0.59 s | about 0.6 s |
| Mean / peak fingertip force | 6.76 / 7.67 N | 4.36 / 7.70 N |
| Peak rod force (limit 45 N) | 44.4 N | 44.5 N |
| Release after the E-STOP | 0.28 s | 0.28 s |

<p align="center"><img src="11_Results/08_Case2_Prosthetic_Hand/05_multichannel_eeg.png" alt="Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected." width="860"><br><sub><b>Fig. 58.</b> Synthetic motor-imagery EEG: accuracy against the number of channels. The trend supports using at least eight electrodes when single grips are to be selected.</sub></p>

## 13. Mathematical model

All equations, with symbols and numbers, are in **[docs/MATHEMATICAL_MODEL.md](docs/MATHEMATICAL_MODEL.md)**. The main relations are:

| Model | Relation |
|---|---|
| EMG level | $u = (y - y_{rest})/(y_{MVC} - y_{rest})$ |
| Fusion | $u_f = 0.6\,u_{EMG} + 0.4\,u_{EEG}$ |
| Controller | $V = K_p e + K_i\int e\,dt - K_d\,\dot y$, with $|V| \le 12$ V |
| Actuator | $\tau\,\dot v = v_0 V/V_{max} - (v_0/F_0)\,F - v$ |
| Exoskeleton cable | $F = \dfrac{n}{\eta}\cdot\dfrac{\kappa k\,q_{MCP} + N L}{r}$, with $\eta = e^{-\mu\theta} = 0.62$ |
| Prosthetic finger | $F = N\,G + F_{friction}$, with $G = dx/ds$ from the linkage |

## 14. MATLAB

There is one folder per case and signal, and **one single file per folder** that contains everything: signal processing, decision, supervisor, controller, device model, figures and numbers. Open the file and press Run; the results go to the folder `results` next to it.

| File | What it does |
|---|---|
| [`Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EEG/case1_exoskeleton_eeg.m) | Reads a real EEG recording and moves the exoskeleton |
| [`Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m`](04_MATLAB/Case1_Hand_Exoskeleton/EMG/case1_exoskeleton_emg.m) | Generates the EMG, detects contractions and moves the exoskeleton |
| [`Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m`](04_MATLAB/Case2_Prosthetic_Hand/EEG/case2_hand_eeg.m) | Reads a real EEG recording and moves the prosthetic hand |
| [`Case2_Prosthetic_Hand/EMG/case2_hand_emg.m`](04_MATLAB/Case2_Prosthetic_Hand/EMG/case2_hand_emg.m) | EMG of the residual forearm and the prosthetic hand |

The code uses no toolboxes. It was run in **GNU Octave**, not in MATLAB itself; the results agree with the Python simulation within 0.1 s and 0.1 N.

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/01_eeg_signal_and_states.png" alt="MATLAB, EEG: real recording 182556, decided states and spectra." width="860"><br><sub><b>Fig. 59.</b> MATLAB, EEG: real recording 182556, decided states and spectra.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EEG/results/04_closed_loop_recording.png" alt="MATLAB, Case 1 with EEG: closed loop on the recording." width="860"><br><sub><b>Fig. 60.</b> MATLAB, Case 1 with EEG: closed loop on the recording.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Hand_Exoskeleton/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 1 with EMG: closed loop." width="860"><br><sub><b>Fig. 61.</b> MATLAB, Case 1 with EMG: closed loop.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/03_hand_mechanics.png" alt="MATLAB, Case 2: mechanics of the hand." width="860"><br><sub><b>Fig. 62.</b> MATLAB, Case 2: mechanics of the hand.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EEG/results/05_safety_test.png" alt="MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog." width="860"><br><sub><b>Fig. 63.</b> MATLAB, Case 2 with EEG: safety test with the E-STOP and the watchdog.</sub></p>

<p align="center"><img src="04_MATLAB/Case2_Prosthetic_Hand/EMG/results/04_closed_loop_emg.png" alt="MATLAB, Case 2 with EMG: closed loop." width="860"><br><sub><b>Fig. 64.</b> MATLAB, Case 2 with EMG: closed loop.</sub></p>

## 15. OpenSim musculoskeletal models

OpenSim [[37]](docs/REFERENCES.md#ref-37) [[38]](docs/REFERENCES.md#ref-38) answers what the control model cannot: what do the muscles have to do? The four studies follow the same folders, each with the model (`.osim`), one Python script, the motion (`.mot`) and the results. All four were run with OpenSim 4.6.

### Case 1 with EEG: the hand is passive

The cables do all the work. A relaxed hand needs at most 9.0 N from the actuator. With muscle tone (spasticity), **opening** is the hard movement: 17.4, 29.1 and 57.4 N at 5, 10 and 20 % tone, all within the 81.9 N of HERO.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/results/03_hand_poses.png" alt="Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand." width="860"><br><sub><b>Fig. 65.</b> Case 1 with EEG: the exoskeleton cable (black) moves the relaxed hand.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EEG/results/01_cable_force_and_muscle_length.png" alt="Actuator force for different muscle tone, and fibre length during closing." width="860"><br><sub><b>Fig. 66.</b> Actuator force for different muscle tone, and fibre length during closing.</sub></p>

### Case 1 with EMG: muscle and exoskeleton share the grip

A hand with 20 % of the normal strength gives only 0.48 N at the EMG threshold; the exoskeleton raises this to up to 3.0 N. While holding, the muscle gives 34 % of the force and the exoskeleton 66 %.

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/results/03_hand_poses.png" alt="Case 1 with EMG: the flexors are active (red) and the cable adds force." width="860"><br><sub><b>Fig. 67.</b> Case 1 with EMG: the flexors are active (red) and the cable adds force.</sub></p>

<p align="center"><img src="06_OpenSim/Case1_Hand_Exoskeleton/EMG/results/02_session_emg.png" alt="Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force." width="860"><br><sub><b>Fig. 68.</b> Activation, finger flexion, and the share of muscle and exoskeleton in the fingertip force.</sub></p>

### Case 2 with EEG: carrying the prosthesis

| Situation (elbow at 90°) | Elbow torque | Highest flexor activation |
|---|---|---|
| Natural arm | 2.91 N·m | 3.7 % |
| Arm with prosthesis | 2.29 N·m | 3.6 % |
| Natural arm with 0.5 kg in the hand | 4.65 N·m | 6.1 % |
| Prosthesis with 0.5 kg in the hand | 4.03 N·m | 6.4 % |

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/results/03_arm_poses.png" alt="Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation." width="860"><br><sub><b>Fig. 69.</b> Case 2 with EEG: arm with the CAD hand; the muscle colour shows the activation.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EEG/results/01_elbow_load.png" alt="Elbow torque, muscle effort and moment arms with and without the prosthesis." width="860"><br><sub><b>Fig. 70.</b> Elbow torque, muscle effort and moment arms with and without the prosthesis.</sub></p>

### Case 2 with EMG: the residual muscle as a signal source

The residual flexor no longer moves a joint but can still contract: 80 N at the EMG threshold, with a shortening of only 4.9 mm at full effort. Its length changes with the elbow, so the EMG should be calibrated with the elbow bent and checked with the elbow straight.

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/results/03_arm_poses.png" alt="Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent." width="860"><br><sub><b>Fig. 71.</b> Case 2 with EMG: the residual flexors (red when active) command the hand; the socket is drawn transparent.</sub></p>

<p align="center"><img src="06_OpenSim/Case2_Prosthetic_Hand/EMG/results/01_residual_muscle.png" alt="Residual finger flexor: force, effect of the fixation length and of the elbow angle." width="860"><br><sub><b>Fig. 72.</b> Residual finger flexor: force, effect of the fixation length and of the elbow angle.</sub></p>

## 16. The application

[`08_GUI/start_application.py`](08_GUI/start_application.py) runs the **whole chain for both devices without any hardware** [[33]](docs/REFERENCES.md#ref-33) [[46]](docs/REFERENCES.md#ref-46) [[47]](docs/REFERENCES.md#ref-47) [[45]](docs/REFERENCES.md#ref-45). It has an English and an Arabic interface, a light and a dark theme, and one start button per device.

<p align="center"><img src="docs/images/gui/01_welcome.png" alt="Welcome page." width="900"><br><sub><b>Fig. 73.</b> Welcome page.</sub></p>

<p align="center"><img src="docs/images/gui/02_case1_eeg.png" alt="Case 1 controlled by EEG: a real recording is replayed." width="900"><br><sub><b>Fig. 74.</b> Case 1 controlled by EEG: a real recording is replayed.</sub></p>

<p align="center"><img src="docs/images/gui/03_case1_fusion.png" alt="Case 1 controlled by EEG and EMG together." width="900"><br><sub><b>Fig. 75.</b> Case 1 controlled by EEG and EMG together.</sub></p>

<p align="center"><img src="docs/images/gui/04_case2_emg.png" alt="Case 2 controlled by EMG (simulated): the slider sets the muscle contraction." width="900"><br><sub><b>Fig. 76.</b> Case 2 controlled by EMG (simulated): the slider sets the muscle contraction.</sub></p>

<p align="center"><img src="docs/images/gui/05_case2_estop.png" alt="Case 2 after the E-STOP: the hand is open and stays open." width="900"><br><sub><b>Fig. 77.</b> Case 2 after the E-STOP: the hand is open and stays open.</sub></p>

<p align="center"><img src="docs/images/gui/06_results.png" alt="Results tab with the result figures of the project." width="900"><br><sub><b>Fig. 78.</b> Results tab with the result figures of the project.</sub></p>

**How to use it**

1. Choose the device on the welcome page.
2. Choose the control signal: **EEG**, **EMG** or **EEG + EMG**.
3. Choose the source: manual states, a recording, or the serial port of the Arduino.
4. Press **Start**. For EMG, move the muscle slider.
5. Try the faults: **E-STOP**, *signal lost*, *electrode off*. The hand opens.
6. **Demo mode** plays an automatic scenario. **Export** writes CSV, PNG, Excel and a one-page PDF report.

**Sample outputs** ([`docs/app_outputs`](docs/app_outputs)), produced by running the application:

| Run | Files |
|---|---|
| Case 1, real EEG recording | [PDF](docs/app_outputs/case1_eeg_recording/report.pdf) · [Excel](docs/app_outputs/case1_eeg_recording/run.xlsx) · [CSV](docs/app_outputs/case1_eeg_recording/run.csv) · [plots](docs/app_outputs/case1_eeg_recording/plots.png) · [event log](docs/app_outputs/case1_eeg_recording/console.txt) |
| Case 1, EEG + EMG demo | [PDF](docs/app_outputs/case1_eeg_emg_demo/report.pdf) · [Excel](docs/app_outputs/case1_eeg_emg_demo/run.xlsx) · [CSV](docs/app_outputs/case1_eeg_emg_demo/run.csv) · [plots](docs/app_outputs/case1_eeg_emg_demo/plots.png) · [event log](docs/app_outputs/case1_eeg_emg_demo/console.txt) |
| Case 2, real EEG recording | [PDF](docs/app_outputs/case2_eeg_recording/report.pdf) · [Excel](docs/app_outputs/case2_eeg_recording/run.xlsx) · [CSV](docs/app_outputs/case2_eeg_recording/run.csv) · [plots](docs/app_outputs/case2_eeg_recording/plots.png) · [event log](docs/app_outputs/case2_eeg_recording/console.txt) |
| Case 2, EMG demo | [PDF](docs/app_outputs/case2_emg_demo/report.pdf) · [Excel](docs/app_outputs/case2_emg_demo/run.xlsx) · [CSV](docs/app_outputs/case2_emg_demo/run.csv) · [plots](docs/app_outputs/case2_emg_demo/plots.png) · [event log](docs/app_outputs/case2_emg_demo/console.txt) |

<p align="center"><img src="docs/app_outputs/case2_eeg_recording/report_preview.png" alt="One-page PDF report of a Case 2 run." width="640"><br><sub><b>Fig. 79.</b> One-page PDF report of a Case 2 run.</sub></p>

### The Windows program

`Application.exe` is one file that contains Python, all libraries, the model, the recordings and the figures. It needs no installation: double-click it and wait 10 to 30 seconds. It is larger than the 100 MB that GitHub allows inside a repository, so it is offered on the **Releases** page; [`Application`](Application) explains the download. Windows may warn that the publisher is unknown, because the file is not signed: click *More info*, then *Run anyway*.

The workflow [`build-windows-exe.yml`](.github/workflows/build-windows-exe.yml) builds the program on a Windows machine at GitHub, and [`08_GUI/build_exe.py`](08_GUI/build_exe.py) builds it on your own computer. The badge at the top counts the downloads.

## 17. Videos

Click a picture to open the video. The devices in the videos are simulations.

| Preview | Video | Content |
|---|---|---|
| <a href="14_Videos/01_Analog_Frontend_Simulation.mp4"><img src="docs/images/video_thumbs/01_Analog_Frontend_Simulation.jpg" width="300" alt="EEG front end"></a> | [EEG front end](14_Videos/01_Analog_Frontend_Simulation.mp4) | Signals at the stages of the analog front end (simulation) |
| <a href="14_Videos/02_Case1_EEG_Control.mp4"><img src="docs/images/video_thumbs/02_Case1_EEG_Control.jpg" width="300" alt="Case 1, EEG"></a> | [Case 1, EEG](14_Videos/02_Case1_EEG_Control.mp4) | The exoskeleton follows a real EEG recording |
| <a href="14_Videos/03_Case1_EMG_Control.mp4"><img src="docs/images/video_thumbs/03_Case1_EMG_Control.jpg" width="300" alt="Case 1, EMG"></a> | [Case 1, EMG](14_Videos/03_Case1_EMG_Control.mp4) | The exoskeleton follows simulated muscle contractions |
| <a href="14_Videos/05_Case2_CAD_Prosthetic_Hand.mp4"><img src="docs/images/video_thumbs/05_Case2_CAD_Prosthetic_Hand.jpg" width="300" alt="Case 2, CAD"></a> | [Case 2, CAD](14_Videos/05_Case2_CAD_Prosthetic_Hand.mp4) | Turntable, mechanism, exploded view |
| <a href="14_Videos/06_Case2_EEG_Control.mp4"><img src="docs/images/video_thumbs/06_Case2_EEG_Control.jpg" width="300" alt="Case 2, EEG"></a> | [Case 2, EEG](14_Videos/06_Case2_EEG_Control.mp4) | The prosthetic hand follows a real EEG recording |
| <a href="14_Videos/07_Case2_EMG_Control.mp4"><img src="docs/images/video_thumbs/07_Case2_EMG_Control.jpg" width="300" alt="Case 2, EMG"></a> | [Case 2, EMG](14_Videos/07_Case2_EMG_Control.mp4) | The prosthetic hand follows simulated muscle contractions |

## 18. Key results

| Item | Case 1: exoskeleton | Case 2: prosthetic hand |
|---|---|---|
| EEG data (shared) | 19 usable recordings, 41 min, 2,306 windows | the same |
| Classifier (shared) | 98.4 % agreement with the pseudo-labels, whole recordings held out (majority baseline 80.4 %) | the same |
| Close command to contact | 4.0 s | 0.59 s |
| Peak fingertip force with EEG (limit) | 2.94 N (3 N) | 7.67 N (7 N) |
| Smallest reliable contraction (EMG, simulated) | 30 % | 25 % |
| Tired muscle: EMG alone / EEG + EMG | 9.4 s / 20.2 s | 12.4 s / 22.6 s |
| Release after the E-STOP | 1.72 s | 0.28 s |
| Safety checks passed | 15 of 15 | 14 of 15 |
| OpenSim | Muscle gives 34 % and the exoskeleton 66 % of the grip | Elbow torque 2.29 N·m against 2.91 N·m for the natural arm |

The full documentation is in the [technical report](12_Report/Technical_Report.pdf) and, in short form, in the [IEEE-format paper](12_Report/IEEE_Paper.pdf).

## 19. Getting started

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
| Firmware | Open `01_Hardware/Firmware/EEG_Acquisition_v2/EEG_Acquisition_v2.ino` in the Arduino IDE with the Adafruit ADS1X15 library |

## 20. Limitations

- **Only the EEG acquisition hardware and its recordings are real.** The EMG signal, both devices and all muscle results are simulations. No patient or healthy user tested anything.
- The recordings carry no ground-truth labels, so the accuracy measures self-consistency and not the validity of the decoded state. Part of the cluster structure follows mains interference and session effects.
- Firmware v2 has not been tested on a board.
- HERO was built and tested by its authors with one healthy volunteer, not by us.
- The prosthetic hand exists only as CAD. Its actuator type, the stiffness of hand and object, and the remaining muscle strength are assumptions.
- On a very stiff object, the prosthetic hand exceeds its force limit for a short time (20.7 N in simulation).
- The fingertip force comes from the model. A real device needs force sensors or a current measurement.
- The OpenSim models are simplified and not validated against a person.
- The MATLAB code was run in GNU Octave only, and the added CAD parts were not opened in SolidWorks.
- A real device needs electrical isolation, a hardware E-STOP, medical supervision and ethical approval. This is **not a medical device**.

## 21. Related work: does a project like this already exist?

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

- The low-cost builds report a working demonstration, which this project does not have for its devices. From their abstracts, none describes a supervisor with a watchdog and E-STOP, a list of safety checks with measured values, or a musculoskeletal analysis. This project adds these, in simulation.
- The combination of EEG and EMG is known from the literature [[14]](docs/REFERENCES.md#ref-14); here it is applied to a weak hand and to an amputated hand with the same software.
- The clinical work uses motor imagery with many electrodes and weeks of training. This project uses **one** channel and a coarse attention state, so its accuracy cannot be compared with those studies.

### Next steps

1. Record labelled EEG sessions with firmware v2.
2. Buy one EMG sensor and replace the assumed EMG values by measured ones.
3. Print the HERO glove and one actuator, and measure force and speed.
4. Print one finger of the prosthetic hand with a soft fingertip, and repeat the stiff-object check.

## 22. References

All references are listed with names and links in **[docs/REFERENCES.md](docs/REFERENCES.md)**. The numbers [1] to [51] are the same as in the technical report. A related paper is kept in [`references`](references) with a comparison to this work.

## 23. Authors and supervision

- **Prepared by:** Ahmed Essam Yahia Hallawa
- **Supervisor:** Dr. Muhammed Gaafar
- Department of Mechatronics Engineering, Faculty of Engineering, Benha University
- Course: Biomechatronics (MAM 433)

## 24. License

The code, the text and the figures of this project are released under the [MIT License](LICENSE). Copyright (c) 2026 Ahmed Essam Yahia Hallawa. The software is an academic prototype, provided as is.

**Not covered by the MIT License:**

- The HERO CAD files and the pictures made from them (`03_CAD_SolidWorks/Case1_Hand_Exoskeleton`): R. S. Araujo and co-authors, **CC BY-NC-SA 4.0**. Give credit, no commercial use, share adaptations under the same licence.
- Papers in [`references`](references): property of their publishers and authors.
