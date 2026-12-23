<div align="center">

# EEG Brain-Controlled Gripper and Prosthetic Hand

**A safety-supervised biomechatronic system that turns a single EEG channel into a grip: acquisition hardware, classifier, supervisor, PID control, CAD, MATLAB, Simulink and OpenSim**

Benha University · Faculty of Engineering · Department of Mechatronics Engineering · Biomechatronics (MAM 433)

![License](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.10%2B-green) ![MATLAB](https://img.shields.io/badge/MATLAB%2FOctave-scripts-orange) ![Simulink](https://img.shields.io/badge/Simulink-model%20generator-yellow) ![OpenSim](https://img.shields.io/badge/OpenSim-models-purple) ![Status](https://img.shields.io/badge/status-academic%20prototype-lightgrey) [![Downloads](https://img.shields.io/github/downloads/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/total?label=Application.exe%20downloads)](https://github.com/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/releases)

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
9. [Control and safety supervisor](#9-control-and-safety-supervisor)
10. [Mathematical model](#10-mathematical-model)
11. [CAD design, Case 1 (V1 to V4)](#11-cad-design-case-1-v1-to-v4)
12. [Case 2 in detail: prosthetic hand](#12-case-2-in-detail-prosthetic-hand)
13. [MATLAB](#13-matlab)
14. [Simulink and Simscape](#14-simulink-and-simscape)
15. [OpenSim musculoskeletal models](#15-opensim-musculoskeletal-models)
16. [The application (GUI, icon, EXE and outputs)](#16-the-application-gui-icon-exe-and-outputs)
17. [Videos](#17-videos)
18. [Summary of the paper: what we did](#18-summary-of-the-paper-what-we-did)
19. [Key results](#19-key-results)
20. [Getting started and updating the repository](#20-getting-started-and-updating-the-repository)
21. [Limitations](#21-limitations)
22. [Related work: does a project like this already exist?](#22-related-work-does-a-project-like-this-already-exist)
23. [References](#23-references)
24. [Authors and supervision](#24-authors-and-supervision)
25. [License](#25-license)

---

## 1. The idea in one picture

A person who cannot close the hand reliably can still modulate attention. Two electrodes on the forehead pick up a few tens of microvolts of brain activity. An analog front end amplifies it, a converter digitises it and software decides whether the user is **Focused**, **Relaxed** or **Sleepy**. A safety supervisor turns that decision into a command and a PID controller moves a gripper (Case 1) or a prosthetic hand (Case 2). When anything goes wrong, the device opens.

The picture at the top of this page shows the chain: brain and electrodes, front end, EEG state, safety and PID, and the two devices. Everything after the front end runs in software and in simulation.

## 2. The problem and the two cases

### 2.1 The problem

Loss of hand function is among the most limiting results of neurological injury and of limb loss, because eating, dressing, writing and using a phone all depend on grasping. More than 15 million people live with spinal cord injury [[1]](docs/REFERENCES.md#ref-1). After stroke, motor dysfunction affects roughly 55 to 75 % of patients, and about 85 % of those have upper-limb impairment [[2]](docs/REFERENCES.md#ref-2); about 40 % of survivors report a persistent lack of upper-limb function [[3]](docs/REFERENCES.md#ref-3). In 2021 there were an estimated 11.9 million new strokes and 93.8 million people living with their consequences [[4]](docs/REFERENCES.md#ref-4) [[5]](docs/REFERENCES.md#ref-5). Limb loss adds another group: about 1.6 million people in the United States in 2005, projected to reach 3.6 million by 2050 [[6]](docs/REFERENCES.md#ref-6), with an updated estimate of 2.3 million in 2019 [[7]](docs/REFERENCES.md#ref-7).

Commercial assistive devices are expensive, and many need residual muscle activity that severely affected users do not have. Non-invasive EEG-based brain-computer interfaces are a low-cost and safe alternative [[8]](docs/REFERENCES.md#ref-8) [[9]](docs/REFERENCES.md#ref-9) [[10]](docs/REFERENCES.md#ref-10), but decoding fine intent from scalp EEG is difficult: a 2025 study reached 80.56 % for two fingers and 60.61 % for three [[11]](docs/REFERENCES.md#ref-11). This project therefore uses a **deliberately coarse three-state interface with fail-safe defaults** instead of fine movement decoding.

### 2.2 The two cases

| | **Case 1: assistive gripper** | **Case 2: prosthetic hand** |
|---|---|---|
| Who it is for | A person who still has the hand but cannot close it reliably (for example after stroke) | A person with a forearm or wrist-level amputation |
| What the device does | Holds an object (a 40 mm cup or bottle neck) between two jaws | Four fingers and a thumb on a socket, driven by tendons |
| Mechanism | Geared DC motor and sector gears | Motor, spool, one tendon per finger (under-actuated), return springs |
| Command | Focused closes, Relaxed opens, Sleepy opens (safe default) | Rest, close, open (movement intention); pinch later |
| Signal | One EEG channel is enough for a coarse attention measure | One channel is **not** enough: multichannel EEG, preferably with EMG, is needed |
| Target force | 3 to 7 N hold force | 5 N at each fingertip (design assumption) |
| Status | Full chain simulated, four CAD designs, EEG front end built | Concept: mathematical model, MATLAB code, CAD and simulation |

<p align="center">
<img src="03_CAD_SolidWorks/V4_Improved_Design/Images/11_hero_grasp_front_left.png" alt="Case 1 gripper" width="420">
<img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/02_prosthesis_power_grasp_iso.png" alt="Case 2 prosthetic hand" width="420">
</p>

### 2.3 Case 1 in detail: the assistive gripper

**Scenario.** The reference user is a chronic post-stroke patient (more than six months after onset) with weakness of one hand and preserved attention. The device is fitted to a forearm brace by a clinician, who checks electrode contact on a signal-quality display. The user concentrates and the jaws close on the cup with at most 7 N; the user relaxes and they open.

| Phase | User action | Device behaviour | Failure and response |
|---|---|---|---|
| Set-up | Clinician fits brace and electrodes | Signal-quality indicator | Poor contact: jaw stays open |
| Calibration | One minute rest, one minute concentration | Check that the two states separate | Small separation: repeat or use manual mode |
| Grasp | Concentrate on the cup | After about 3 s of stable state the jaws close, at most 7 N | Distraction: delayed or no grasp (not hazardous) |
| Hold | Drink while relaxed but attentive | Grip held while the state stays Focused | State flips by error: object is released (design trade-off) |
| Release | Relax | After three Relaxed windows the jaws open | About 3 s latency from the debounce |
| Any time | E-STOP, cable pulled, drowsiness | Opens within 1 s | none |

**Requirements derived from the scenario.**

| Requirement | Target | Status |
|---|---|---|
| Grip force | 2 to 7 N for objects up to 300 g | 7 N software ceiling, 10.8 N current-limited capability |
| Response time | Below 5 s | About 3 s debounce plus 0.3 s motion |
| Fail-safe | Any fault opens the jaw | Verified in simulation (47 checks) |
| Mass on the forearm | Below 300 g | 236 g (V3) |
| Battery life | At least 2 h | Not measured |
| Autonomy | No PC on the arm | Not met: a PC or a stronger microcontroller is still needed |

**Hazards and how they are handled.** A simplified failure-modes assessment (not a formal IEC 60601 or ISO 14971 risk file [[41]](docs/REFERENCES.md#ref-41) [[42]](docs/REFERENCES.md#ref-42)) lists: a wrong state decoded while holding a hot or sharp object (three-window confirmation, force ceiling, manual mode), signal loss while carrying (design choice: open on signal loss; a real device would need a self-locking mechanism), a stiff object causing a high transient force (force ceiling, current limit, compliant TPU pads and later the series-elastic coupler), a software hang (2.5 s watchdog and E-STOP) and skin irritation (Ag/AgCl electrodes).

**Problems we met and how we solved them.**

| Problem found | How it was solved |
|---|---|
| The recordings were sampled at only 37 Hz, not the assumed 10 to 250 Hz | Found by a data audit; firmware v2 samples at 250 Hz (not yet tested on a board) |
| 50 Hz mains aliased to 13 Hz, inside the EEG band | Documented; cleaning study quantifies the effect; firmware v2 and a digital notch fix it at the source |
| 10 mV quantisation from two-decimal printing | Firmware v2 sends raw 16-bit counts |
| No ground-truth labels | k-means pseudo-labels, reported honestly as self-consistency; labelled sessions are the first item of future work |
| State estimator kept a stale state after signal dropout | Found by the safety checks and corrected |
| Transient force of 24 N with a very stiff object (check X15) | Force ceiling and current limit; design V4 adds a series-elastic coupler that lowers it to 7.5 N in simulation |
| Controller tuned on V1 might not suit later jaws | Reflected inertia changed by less than 1 % (V2) and the rotor dominates inertia (V3), so no re-tuning was needed |
| Device must attach to a user | V2 mount base and strap slots, V3 forearm brace, V4 quick-release rail |

### 2.4 Case 2 in detail: the prosthetic hand

**Why a second case.** A person with an amputation needs a different device: a hand with fingers, mounted on a socket, giving deliberate commands rather than a coarse attention signal.

**Why one EEG channel is not enough.** Deliberate commands are decoded from movement intention (motor imagery or attempted movement), which appears as a reduction of mu (8 to 12 Hz) and beta (13 to 30 Hz) power over the sensorimotor cortex [[21]](docs/REFERENCES.md#ref-21) [[27]](docs/REFERENCES.md#ref-27). These patterns differ between commands and between users, and a single channel mixes the sources. A montage of at least eight electrodes (for example C3, Cz, C4 and neighbours) sampled at 250 Hz or more with a multichannel front end such as the ADS1299 [[23]](docs/REFERENCES.md#ref-23) allows common spatial pattern filtering [[22]](docs/REFERENCES.md#ref-22) [[26]](docs/REFERENCES.md#ref-26). Prosthetic hands in clinical use are mainly driven by surface EMG [[33]](docs/REFERENCES.md#ref-33) [[34]](docs/REFERENCES.md#ref-34), so a hybrid EEG and EMG scheme is proposed. It is a concept only and was not implemented.

**What we did for Case 2.**

1. A mathematical model of a tendon-driven finger and hand (kinematics, Jacobian, tendon excursion, tension, spool and motor torque), see [Mathematical model](docs/MATHEMATICAL_MODEL.md).
2. MATLAB code (`04_MATLAB/Case2_Prosthetic_Hand`) that reproduces the Python values in Octave.
3. A Simulink model generator (`build_prosthesis_model.m`), generated but not run.
4. A parametric CAD model of 21 parts (socket shell, wrist unit, palm with actuator bay, battery, EEG and driver board, four fingers of three phalanges and a thumb), exported as STEP and STL with an assembly, four drawings and a parameter file. Hand size, finger length, palm size, skin colour and socket length are parameters. Estimated mass 386 g (assumptions).
5. A closed-loop simulation on a real EEG recording using the same supervisor and PID.
6. A synthetic multichannel demonstration with CSP.
7. A tab in the application with its own plant, gauges and CAD view.

**Results.** Four fingers together need about 148 N of tendon tension, a spool torque of 1.11 N·m and 2.55 rad of spool rotation for 5 N at every fingertip; the tension is large because the tendon moment arms (5 to 8 mm) are about one tenth of the finger length. A small N20-type gearmotor is far too weak, so a larger motor or a motor per finger would be needed. In the closed loop on recording 182556 the peak tendon tension was 148 N, the peak current 0.59 A and the index fingertip force about 5.1 N.

**Known limits of the design.** The thumb is long and flat, there is no wrist rotation, no tendon routing and no cosmetic glove, and the socket must be made to measure by a prosthetist. All moment arms, springs and contact stiffness are assumptions.

## 3. How the system works, step by step

The complete chain has seven steps.

1. **Electrodes** on the forehead pick up a few tens of microvolts of brain activity, about a thousand times smaller than an ECG and buried in mains, muscle and eye-movement interference.
2. **AD620 instrumentation amplifier and TL072 filter stage** amplify the difference between two electrodes and reject what both share [[20]](docs/REFERENCES.md#ref-20).
3. **ADS1115 16-bit ADC and Arduino** turn the signal into numbers and send them to the computer (about 37 samples per second in the recorded data).
4. **Windowing and features.** Software cuts the signal into 3 s windows (hop 1 s), rejects flat, saturated or motion-dominated windows and computes 13 features.
5. **Classifier.** A Random Forest [[15]](docs/REFERENCES.md#ref-15) decides Relaxed, Focused or Sleepy.
6. **Supervisor.** Accepts a decision only after three consecutive agreeing windows with confidence of at least 0.5 and turns it into a jaw target; the safe action (open) applies whenever something is wrong.
7. **PID controller** drives the motor model so that the jaw reaches the target without exceeding the force limit.

| State | What it indicates | Command |
|---|---|---|
| Focused | High engagement index (more beta, less alpha and theta) | Close the jaw, target 0.60 rad |
| Relaxed | More alpha power, lower engagement index | Open and release |
| Sleepy | Slow activity (delta, theta) dominates | Open: the safe default |
| Signal lost | Flat, saturated or noisy window, no decision for 2.5 s | Open (watchdog) |


<p align="center"><img src="docs/images/report_figures/architecture.png" alt="System architecture. Yellow blocks are real hardware, blue is signal processing, red is the safety supervisor, green is control and purple is the plant model. The encoder angle and a force estimate are fed back to the controller." width="860"><br><sub><b>Fig. 1.</b> System architecture. Yellow blocks are real hardware, blue is signal processing, red is the safety supervisor, green is control and purple is the plant model. The encoder angle and a force estimate are fed back to the controller.</sub></p>


## 4. What is real and what is simulated

| Part | Status | Evidence |
|---|---|---|
| EEG acquisition (electrodes, AD620, TL072, ADS1115, Arduino) | **Built and tested** | Photographs, oscilloscope tests, 21 recordings on 2 December 2026 (19 usable) |
| Signal processing and classifier | Software, run on the real recordings | Pseudo-labels from k-means, so accuracy is self-consistency |
| Supervisor and PID | Software with a simulated plant | 47 scripted safety checks |
| Gripper (Case 1), designs V1 to V4 | Designed in CAD only | STEP/STL files, drawings, renders; not 3D-printed, not stress-analysed |
| Prosthetic hand (Case 2) | Concept and simulation | Mathematical model, MATLAB code, CAD; many assumed parameters |
| OpenSim, MATLAB, Simulink, Simscape | OpenSim and Octave were run; MATLAB, Simulink and SolidWorks were not | Scripts and result files |

## 5. Repository map

A short list of which folders belong to Case 1, Case 2 or both is in **[CASES_MAP.md](CASES_MAP.md)**.

| Folder | Contents |
|---|---|
| [`01_Hardware`](01_Hardware) | Arduino firmware (`EEG_Acquisition_v2.ino`) and the Proteus circuit |
| [`02_Test_Pictures`](02_Test_Pictures) | Photos of the real bench setup and GUI screenshots |
| [`03_CAD_SolidWorks`](03_CAD_SolidWorks) | CAD for the four gripper designs and the Case 2 hand: STEP, STL, drawings, design-evolution comparisons |
| [`04_MATLAB`](04_MATLAB) | MATLAB and Octave code for both cases |
| [`05_Simulink_Simscape`](05_Simulink_Simscape) | Scripts that build the Simulink model and a Simscape component |
| [`06_OpenSim`](06_OpenSim) | Finger, pinch and hand-forearm models, motions and result figures |
| [`08_GUI`](08_GUI) | Desktop application, the `eegbio` Python package, trained model, EXE build kit |
| [`09_Data`](09_Data) | Raw and processed EEG recordings |
| [`10_Mechatronics_Simulation`](10_Mechatronics_Simulation) | Closed-loop logs and PID gains |
| [`11_Results`](11_Results) | Classification, PID, safety, signals, toolchain, kinematics and Case 2 figures |
| [`12_Report`](12_Report) | Technical report and IEEE paper (PDF and DOCX) |
| [`13_Presentation`](13_Presentation) | Presentation (PPTX and PDF) |
| [`14_Videos`](14_Videos) | Eleven demonstration videos |
| [`docs`](docs) | Mathematical model, references, README figures, sample application outputs |
| [`references`](references) | Related papers |

### How to read this repository

| If you want to... | Start here |
|---|---|
| Understand the idea in five minutes | Sections 1 to 4 of this page, then the [videos](#17-videos) |
| Try the software | [The application](#16-the-application-gui-icon-exe-and-outputs), then [Getting started](#20-getting-started-and-updating-the-repository) |
| Check the engineering | [Mathematical model](docs/MATHEMATICAL_MODEL.md), sections 9 to 15, and the [technical report](12_Report/Technical_Report.pdf) |
| See the design history | [CAD design](#11-cad-design-case-1-v1-to-v4) |
| Reproduce the simulations | [MATLAB](#13-matlab), [Simulink](#14-simulink-and-simscape), [OpenSim](#15-opensim-musculoskeletal-models) |
| Find the sources | [References](docs/REFERENCES.md) |

### Glossary

| Term | Meaning |
|---|---|
| EEG | Electroencephalography: electrical brain activity measured on the scalp |
| BCI | Brain-computer interface: a system that turns brain signals into commands |
| Pseudo-label | A label produced by clustering (k-means) instead of by a human annotator |
| Debounce | Accepting a decision only after several consecutive agreeing windows |
| Supervisor | The safety layer between the classifier and the controller |
| Watchdog | A timer that opens the device if no decision arrives for 2.5 s |
| E-STOP | Emergency stop: forces the device open and keeps it there |
| PID | Proportional-integral-derivative position controller |
| Anti-windup | Prevents the integral term from growing while the motor is saturated |
| Series-elastic coupler | A spring between motor and jaw that limits the force peak on impact |
| CSP | Common spatial patterns: a spatial filter for multichannel EEG |
| EMG | Electromyography: electrical muscle activity |
| DOF | Degrees of freedom |
| Simulink / Simscape | MATLAB tools for block-diagram and physical-network models |
| OpenSim | Open-source software for musculoskeletal simulation |
| STEP / STL | Neutral CAD exchange format / mesh format for 3D printing |

## 6. Hardware and EEG acquisition

The acquisition chain is the only physically built part: **electrodes, AD620, TL072, ADS1115, Arduino**. The photographs below were taken on the bench during construction and testing.

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/analog_stage_on_bench_card.jpg" alt="The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments." width="620"><br><sub><b>Fig. 2.</b> The analog stage on a breadboard (AD620 and TL072) on the lab bench, connected with crocodile leads to the test instruments.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/power_supply_and_breadboard_card.jpg" alt="The analog stage next to the bench power supply that provides the dual supply rails." width="760"><br><sub><b>Fig. 3.</b> The analog stage next to the bench power supply that provides the dual supply rails.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/function_generator_10Hz_card.jpg" alt="A function generator set to 10 Hz, used as a known test input for the front end." width="760"><br><sub><b>Fig. 4.</b> A function generator set to 10 Hz, used as a known test input for the front end.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/scope_sine_input_card.jpg" alt="The oscilloscope shows the clean 10 Hz sine used as the input signal." width="620"><br><sub><b>Fig. 5.</b> The oscilloscope shows the clean 10 Hz sine used as the input signal.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/oscilloscope_sine_test_card.jpg" alt="The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen." width="760"><br><sub><b>Fig. 6.</b> The oscilloscope (full view) measuring the sine at the front end during the test; the measured frequency and amplitude appear on the right of the screen.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_wiring_top_card.jpg" alt="Top view of the analog stage wiring on the breadboard." width="760"><br><sub><b>Fig. 7.</b> Top view of the analog stage wiring on the breadboard.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_arduino_ads1115_card.jpg" alt="The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards." width="760"><br><sub><b>Fig. 8.</b> The complete acquisition board: Arduino, the ADS1115 converter module and the analog stage, wired on two breadboards.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/breadboard_with_keyboard_card.jpg" alt="The same board next to the laptop that receives the serial stream." width="760"><br><sub><b>Fig. 9.</b> The same board next to the laptop that receives the serial stream.</sub></p>

<p align="center"><img src="02_Test_Pictures/Real_Hardware_Photos_Professional/live_eeg_plot_card.jpg" alt="The live EEG plot on the laptop screen during a recording session." width="760"><br><sub><b>Fig. 10.</b> The live EEG plot on the laptop screen during a recording session.</sub></p>

The photographs show the real front end being tested with a known sine first and then used to record EEG.

### Circuit design and simulation

The analog front end was also simulated in Proteus ([`01_Hardware/Proteus_Circuit`](01_Hardware/Proteus_Circuit)). The schematic shows the AD620 and TL072 stages with the analysis graphs; the oscilloscope window shows four channels at different nodes of the chain.

<p align="center"><img src="01_Hardware/Proteus_Circuit/Circuit_Design.PNG" alt="Proteus schematic of the analog front end." width="860"><br><sub><b>Fig. 11.</b> Proteus schematic of the analog front end.</sub></p>

<p align="center"><img src="01_Hardware/Proteus_Circuit/Simulation.PNG" alt="Proteus digital oscilloscope during the simulation (four channels at different nodes)." width="860"><br><sub><b>Fig. 12.</b> Proteus digital oscilloscope during the simulation (four channels at different nodes).</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/03_sensing_chain.png" alt="The sensing chain from electrode to numbers." width="860"><br><sub><b>Fig. 13.</b> The sensing chain from electrode to numbers.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/04_frontend_bode.png" alt="Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference." width="860"><br><sub><b>Fig. 14.</b> Simulated frequency response of the analog front end: it passes the EEG band and rejects out-of-band interference.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/05_frontend_signals.png" alt="Signals at the front-end stages in simulation." width="860"><br><sub><b>Fig. 15.</b> Signals at the front-end stages in simulation.</sub></p>

### Firmware

`01_Hardware/Firmware/EEG_Acquisition_v2/EEG_Acquisition_v2.ino` fixes the faults found in the recorded data: ADS1115 in continuous mode at 250 samples per second, 115200 baud, and raw 16-bit counts so that no resolution is lost. **It has not been tested on a board yet.** Test it with the serial monitor first: about 250 lines per second should appear. Wiring: ADS1115 on I2C (A4/A5), EEG channel on A1.

## 7. Data audit and signal processing

[`09_Data`](09_Data) holds 21 raw recordings of 2 December 2026 (19 usable, 41 minutes, 2,306 windows of 3 s) in `raw_recordings` and the computed features in `processed`.

**What the audit found.**

- The effective sampling rate was **37 Hz**, limited by 9600 baud text output, not by the Arduino delay.
- At 37 Hz the 50 Hz mains interference **aliases to 13 Hz**, inside the EEG alpha and beta range.
- Voltages were printed with two decimals, giving **10 mV steps**, although one ADS1115 step is 0.125 mV.

<p align="center"><img src="11_Results/04_Data_and_Signals/data_audit.png" alt="Data audit of the recordings: sampling rate, duration and signal properties per recording." width="860"><br><sub><b>Fig. 16.</b> Data audit of the recordings: sampling rate, duration and signal properties per recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/02_spectrogram_182556.png" alt="Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference." width="860"><br><sub><b>Fig. 17.</b> Recording 182556: signal and spectrogram with the 13 Hz alias of the mains interference.</sub></p>

**Python modules** in [`08_GUI/software/eegbio`](08_GUI/software/eegbio):

| Module | Role |
|---|---|
| `io.py` | Load recordings and serial streams |
| `cleaning.py`, `preprocess.py` | Quality gate, filtering, notch and cleaning |
| `features.py` | 13 scale-free features per 3 s window (hop 1 s) |
| `states.py` | State definitions and state estimator |
| `controller.py` | Safety supervisor, set-point shaper and PID |
| `actuator.py`, `simulation.py` | Motor, gearbox and contact model, closed-loop simulation |
| `config.py` | Parameters |

The features are the relative band powers, the engagement index, Hjorth parameters [[14]](docs/REFERENCES.md#ref-14), zero-crossing rate and kurtosis; the power spectrum uses Welch's method [[12]](docs/REFERENCES.md#ref-12) and the engagement index follows [[13]](docs/REFERENCES.md#ref-13).

<p align="center"><img src="11_Results/04_Data_and_Signals/06_data_cleaning_examples.png" alt="Examples of data cleaning on a recording." width="860"><br><sub><b>Fig. 18.</b> Examples of data cleaning on a recording.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/10_cleaning_study.png" alt="Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap." width="860"><br><sub><b>Fig. 19.</b> Cleaning study: effect of each cleaning variant on the cluster structure (black bars: the deployed pipeline). Notch filtering at 13 Hz shrinks the cluster gap.</sub></p>

The cleaning study shows that **part of the pseudo-label structure comes from mains interference and session differences**, not only from brain state. This is why the classification result below is reported as self-consistency.

## 8. State classification

Three classes (Sleepy 1,853, Focused 303 and Relaxed 150 windows) were defined by k-means clustering because the recordings carry no ground-truth labels. A Random Forest on the 13 features reproduces them with **98.4 % accuracy** (balanced accuracy 97.5 %, macro-F1 0.966) when whole recordings are held out (5-fold GroupKFold), against 80.4 % for the majority baseline and 13.6 % for the original voltage rule.

<p align="center"><img src="11_Results/04_Data_and_Signals/01_example_windows_per_state.png" alt="Example EEG windows for each state." width="860"><br><sub><b>Fig. 20.</b> Example EEG windows for each state.</sub></p>

<p align="center"><img src="11_Results/01_Classification/00_classifier_evaluation_overview.png" alt="Classifier evaluation overview." width="860"><br><sub><b>Fig. 21.</b> Classifier evaluation overview.</sub></p>

<p align="center"><img src="11_Results/01_Classification/01_confusion_matrix_random_forest.png" alt="Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages)." width="860"><br><sub><b>Fig. 22.</b> Confusion matrix of the Random Forest, leave-recordings-out (counts and row percentages).</sub></p>

<p align="center"><img src="11_Results/01_Classification/04_feature_importance.png" alt="Feature importance: which of the 13 features the Random Forest relies on." width="860"><br><sub><b>Fig. 23.</b> Feature importance: which of the 13 features the Random Forest relies on.</sub></p>

<p align="center"><img src="11_Results/04_Data_and_Signals/pseudo_label_by_recording.png" alt="Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect." width="860"><br><sub><b>Fig. 24.</b> Pseudo-labels by recording: some recordings are classified as one state throughout, which shows the session effect.</sub></p>

The trained model is in [`08_GUI/software/models`](08_GUI/software/models). The MATLAB port uses a simpler nearest-centroid classifier exported from the Python model.

## 9. Control and safety supervisor

The supervisor maps decisions to a jaw target with fixed priorities (E-STOP, then watchdog or lost signal, then Sleepy, then Focused, then Relaxed). A set-point shaper (rate limiter and smoother) feeds a **PID** with derivative on measurement, conditional-integration anti-windup, integral separation and integrator reset on target jumps; the gains ($K_p = 10.81$, $K_i = 2.19$, $K_d = 0.001$) were tuned by differential evolution [[16]](docs/REFERENCES.md#ref-16) [[17]](docs/REFERENCES.md#ref-17).

<p align="center"><img src="11_Results/02_Control_PID/10_pid_block_diagram.png" alt="Block diagram of the controller: supervisor, set-point shaper, PID and plant." width="860"><br><sub><b>Fig. 25.</b> Block diagram of the controller: supervisor, set-point shaper, PID and plant.</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/11_pid_terms_explained.png" alt="What each PID term does." width="860"><br><sub><b>Fig. 26.</b> What each PID term does.</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/00_pid_comparison_table.png" alt="Comparison of three controllers: P only, hand-tuned PI and the optimised PID. The optimised PID reaches the force capability (10.8 N) without overshoot." width="860"><br><sub><b>Fig. 27.</b> Comparison of three controllers: P only, hand-tuned PI and the optimised PID. The optimised PID reaches the force capability (10.8 N) without overshoot.</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/12_pid_bode_margins.png" alt="Bode plot of the open loop for the three controllers; the optimised PID has a phase margin of about 82° and a gain margin of about 54 dB [35]." width="860"><br><sub><b>Fig. 28.</b> Bode plot of the open loop for the three controllers; the optimised PID has a phase margin of about 82° and a gain margin of about 54 dB [[35]](docs/REFERENCES.md#ref-35).</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/13_pid_gain_map.png" alt="Rise time, overshoot and settling time over a Kp-Ki grid (free jaw, step to 0.60 rad)." width="860"><br><sub><b>Fig. 29.</b> Rise time, overshoot and settling time over a Kp-Ki grid (free jaw, step to 0.60 rad).</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/14_pid_antiwindup_noise.png" alt="Anti-windup comparison and the effect of derivative gain with encoder noise." width="860"><br><sub><b>Fig. 30.</b> Anti-windup comparison and the effect of derivative gain with encoder noise.</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/15_pid_robustness.png" alt="Robustness: phase margin, crossover frequency and gain margin over 300 random plants." width="860"><br><sub><b>Fig. 31.</b> Robustness: phase margin, crossover frequency and gain margin over 300 random plants.</sub></p>

<p align="center"><img src="11_Results/02_Control_PID/closed_loop_182556.png" alt="Closed loop on real recording 182556: EEG, engagement index, state, jaw angle and grip force." width="860"><br><sub><b>Fig. 32.</b> Closed loop on real recording 182556: EEG, engagement index, state, jaw angle and grip force.</sub></p>

### Safety verification

47 scripted safety checks run on the supervisor and the plant: **46 pass and 1 is a documented limitation** (X15: a transient force peak of 24 N with a very stiff object in the V3 design, lowered to 7.5 N by the V4 series-elastic coupler in simulation). The checks also exposed one fault in the state estimator (stale state after signal dropout), which was corrected. This is a verification of supervisor logic under scripted and randomised conditions, not a clinical or regulatory safety claim.

<p align="center"><img src="11_Results/03_Safety/safety_scenario.png" alt="Core safety scenario: focus, relax, E-STOP while gripping, drowsiness, signal loss and watchdog." width="860"><br><sub><b>Fig. 33.</b> Core safety scenario: focus, relax, E-STOP while gripping, drowsiness, signal loss and watchdog.</sub></p>

<p align="center"><img src="11_Results/03_Safety/03_extended_scenarios.png" alt="Extended scenarios: E-STOP while closing, jammed jaw then release, 40 random plants, object stiffness, low battery and ten E-STOP presses." width="860"><br><sub><b>Fig. 34.</b> Extended scenarios: E-STOP while closing, jammed jaw then release, 40 random plants, object stiffness, low battery and ten E-STOP presses.</sub></p>

<p align="center"><img src="11_Results/03_Safety/01_safety_checks_table_1.png" alt="Safety check results, table 1 of 4." width="860"><br><sub><b>Fig. 35.</b> Safety check results, table 1 of 4.</sub></p>

<p align="center"><img src="11_Results/03_Safety/01_safety_checks_table_2.png" alt="Safety check results, table 2 of 4." width="860"><br><sub><b>Fig. 36.</b> Safety check results, table 2 of 4.</sub></p>

<p align="center"><img src="11_Results/03_Safety/01_safety_checks_table_3.png" alt="Safety check results, table 3 of 4." width="860"><br><sub><b>Fig. 37.</b> Safety check results, table 3 of 4.</sub></p>

<p align="center"><img src="11_Results/03_Safety/01_safety_checks_table_4.png" alt="Safety check results, table 4 of 4." width="860"><br><sub><b>Fig. 38.</b> Safety check results, table 4 of 4.</sub></p>

## 10. Mathematical model

The full derivation is on its own page: **[Mathematical model](docs/MATHEMATICAL_MODEL.md)**. The main equations of the Case 1 gripper are:

| Part | Equation |
|---|---|
| Motor winding | $L\,\dfrac{di}{dt} = V - R\,i - K_e\,\omega$ |
| Motor torque (current-limited) | $\tau_m = K_t \min(i,\, I_{max})$ |
| Gear train | $q = \theta / N$, $\quad J_{eq}\,\dot\omega = \tau_m - b_{eq}\omega - (\tau_s+\tau_f+\tau_c)/(N\eta)$ |
| Contact | $\tau_c = k_{obj}(q-q_{obj}) + c_{obj}\max(\dot q, 0)$, $\quad F = \tau_c/\text{arm}$ |
| Static force | $F \approx N\,\eta\,K_t\, i / \text{arm}$, giving $F_{max} = 10.83$ N at $I_{max} = 0.6$ A |
| Plant | $G(s) = \dfrac{K_t/N}{(J_{eq}s^2 + b_{eq}s + k_s/N^2)(Ls+R) + K_t K_e s}$ with poles at $-3686$, $-64$, $-0.04$ rad/s |

For Case 2 the tendon statics are $d = \sum r_i q_i$, $\boldsymbol\tau = J^\top \mathbf F$ and $T = \max_i (|\tau_i| + k_i q_i)/r_i$. See the page for all equations and parameter values.

<p align="center"><img src="11_Results/06_Kinematics/01_gripper_kinematics.png" alt="Gripper kinematics: jaw positions, pad gap, inverse kinematics and force capability." width="860"><br><sub><b>Fig. 39.</b> Gripper kinematics: jaw positions, pad gap, inverse kinematics and force capability.</sub></p>

<p align="center"><img src="11_Results/06_Kinematics/02_gripper_forward_backward.png" alt="Forward (grasp) and backward (release) motion from the closed loop, with the static force equation." width="860"><br><sub><b>Fig. 40.</b> Forward (grasp) and backward (release) motion from the closed loop, with the static force equation.</sub></p>

<p align="center"><img src="11_Results/06_Kinematics/03_finger_kinematics.png" alt="Finger forward kinematics, fingertip path, tendon excursion and Jacobian singular values." width="860"><br><sub><b>Fig. 41.</b> Finger forward kinematics, fingertip path, tendon excursion and Jacobian singular values.</sub></p>

<p align="center"><img src="11_Results/06_Kinematics/04_case1_model_curves.png" alt="Case 1 model curves: static force against current, contact law and free-jaw step response." width="860"><br><sub><b>Fig. 42.</b> Case 1 model curves: static force against current, contact law and free-jaw step response.</sub></p>

## 11. CAD design, Case 1 (V1 to V4)

The gripper was developed in four stages so that the history can be followed and extended. Every version has parametric STEP and STL files, a dimensioned drawing set, a bill of materials and mass properties, and a controller tuned on V1 stays valid for the later versions because the reflected jaw inertia barely changes. The files were generated programmatically (CadQuery) and are meant to be opened in SolidWorks or any STEP viewer.

| Version | Stage | Main changes | Mass |
|---|---|---|---|
| **V1** | First design | Sharp-edged housing, jaws, grip pads and gear coupling; no way to attach it to a user | 123 g |
| **V2** | Improved | Rounded housing (9 mm radius), ridged TPU pads, mount base with screws, cable port, status LED | 159 g |
| **V3** | Final design | Tapered jaws, fingertip-shaped pads, battery pack, driver board, forearm brace shell | 236 g |
| **V4** | Serviceable and compliant | Series-elastic coupler, involute gears, force-sensor films, gasket, battery door, quick-release rail, PETG | 318.6 g |

### V1: the first design
V1 already has working kinematics and contact geometry: a sharp-edged rectangular housing, two jaws driven through a gear coupling by an N20 gearmotor and flat TPU grip pads. It cannot be attached to anything.

<p align="center"><img src="03_CAD_SolidWorks/V1_Initial_Design/Images/01_assembly_open_iso.png" alt="V1, assembly open (isometric)." width="760"><br><sub><b>Fig. 43.</b> V1, assembly open (isometric).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/V1_Initial_Design/Images/02_assembly_grasp_iso.png" alt="V1 gripping a 40 mm object." width="760"><br><sub><b>Fig. 44.</b> V1 gripping a 40 mm object.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/V1_Initial_Design/Drawings/D1_Assembly_Top_Open.png" alt="V1 dimensioned drawing, top view." width="760"><br><sub><b>Fig. 45.</b> V1 dimensioned drawing, top view.</sub></p>

### V1 to V2: making it a usable product
V2 keeps the kinematics and the contact geometry so that the controller stays valid, and improves the design.

| Item | V1 | V2 | Reason |
|---|---|---|---|
| Housing | Sharp box | 9 mm corner radius, softened edges | Safer, more comfortable, closer to a manufactured product |
| Grip pads | Flat TPU strips | Ridged faces, rounded corners | Better friction on smooth objects without raising the force |
| Mounting | None | Mount base with four bolt holes and two strap slots, M3 screws | The device must be fixed to a brace, tray or armrest |
| Back cover | Plain plate | Cable port with strain relief and three vent slots | Protected exit for EEG and power leads, heat from the driver |
| User feedback | None | Status LED recess and LED part | User and clinician see the decoded state |
| Mass | 123 g | 159 g | Added mount, screws, boss |

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/01_grasp_pose_v1_vs_v2.png" alt="Grasp pose of V1 (left) and V2 (right)." width="860"><br><sub><b>Fig. 46.</b> Grasp pose of V1 (left) and V2 (right).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/02_exploded_v1_vs_v2.png" alt="Exploded views: V2 adds the mount base, screws and LED." width="860"><br><sub><b>Fig. 47.</b> Exploded views: V2 adds the mount base, screws and LED.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/03_rear_v1_vs_v2.png" alt="Rear views: V2 adds the cable port, vent slots and strap slots." width="860"><br><sub><b>Fig. 48.</b> Rear views: V2 adds the cable port, vent slots and strap slots.</sub></p>

### V2 to V3: battery, driver and forearm brace
V3 makes the device self-contained: a battery pack, a driver board and a forearm brace shell are added and the jaws are tapered with fingertip-shaped pads. The mass rises to 236 g. The load inertia contributes only 0.06 % of the reflected inertia, so the PID needed no re-tuning.

<p align="center"><img src="03_CAD_SolidWorks/V3_Final_Design/Images/11_hero_grasp_front_left.png" alt="V3 gripping the object." width="760"><br><sub><b>Fig. 49.</b> V3 gripping the object.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/11_v2_vs_v3_grasp.png" alt="Grasp pose of V2 (left) and V3 (right)." width="860"><br><sub><b>Fig. 50.</b> Grasp pose of V2 (left) and V3 (right).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/12_v2_vs_v3_exploded.png" alt="Exploded views: V3 adds the battery pack, driver board and forearm brace shell." width="860"><br><sub><b>Fig. 51.</b> Exploded views: V3 adds the battery pack, driver board and forearm brace shell.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/10_v3_plant_check.png" alt="Plant check: the V3 geometry feeds the same controller and simulation." width="860"><br><sub><b>Fig. 52.</b> Plant check: the V3 geometry feeds the same controller and simulation.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/V3_Final_Design/Drawings/D2_Jaw_Detail.png" alt="V3 drawing D2: tapered jaw detail." width="860"><br><sub><b>Fig. 53.</b> V3 drawing D2: tapered jaw detail.</sub></p>

### V3 to V4: serviceability and compliance
The safety checks showed a 24 N transient force with a very stiff object. V4 adds a **series-elastic coupler** [[32]](docs/REFERENCES.md#ref-32) between the motor and the jaws, replaces simplified teeth by involute gears, adds force-sensor films, a gasket, a battery door and a quick-release rail, and uses PETG. In simulation (with an assumed stiffness) it lowers the stiff-object force peak from **24 N to 7.5 N**. The mass rises to 318.6 g, which is above the 300 g requirement; this is an open point for further work.

<p align="center"><img src="03_CAD_SolidWorks/V4_Improved_Design/Images/11_hero_grasp_front_left.png" alt="V4 gripping the object." width="760"><br><sub><b>Fig. 54.</b> V4 gripping the object.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/21_v3_vs_v4_grasp.png" alt="Grasp pose of V3 (left) and V4 (right)." width="860"><br><sub><b>Fig. 55.</b> Grasp pose of V3 (left) and V4 (right).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/22_v3_vs_v4_exploded.png" alt="Exploded views of V3 (left) and V4 (right)." width="860"><br><sub><b>Fig. 56.</b> Exploded views of V3 (left) and V4 (right).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/23_v3_vs_v4_gears.png" alt="Sector gears: simplified teeth (V3) and involute teeth (V4)." width="860"><br><sub><b>Fig. 57.</b> Sector gears: simplified teeth (V3) and involute teeth (V4).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Design_Evolution/20_v4_series_elastic_effect.png" alt="Force with and without the series-elastic coupler (simulation, assumed stiffness)." width="860"><br><sub><b>Fig. 58.</b> Force with and without the series-elastic coupler (simulation, assumed stiffness).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/V4_Improved_Design/Images/07_exploded_view.png" alt="V4 exploded view." width="760"><br><sub><b>Fig. 59.</b> V4 exploded view.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/V4_Improved_Design/Drawings/D1_Assembly_Top_Open.png" alt="V4 assembly drawing, top view." width="760"><br><sub><b>Fig. 60.</b> V4 assembly drawing, top view.</sub></p>

## 12. Case 2 in detail: prosthetic hand

The reasoning, mathematics and results of Case 2 are described in [section 12](#12-case-2-in-detail-prosthetic-hand) and in the [Mathematical model](docs/MATHEMATICAL_MODEL.md). The CAD model and the simulation results follow.

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/01_prosthesis_open_iso.png" alt="Case 2 hand in the open pose." width="760"><br><sub><b>Fig. 61.</b> Case 2 hand in the open pose.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/02_prosthesis_power_grasp_iso.png" alt="Power grasp of a 40 mm cylinder." width="760"><br><sub><b>Fig. 62.</b> Power grasp of a 40 mm cylinder.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/03_prosthesis_pinch_iso.png" alt="Pinch grasp." width="760"><br><sub><b>Fig. 63.</b> Pinch grasp.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/06_prosthesis_exploded.png" alt="Exploded view: socket shell, wrist unit, palm with actuator bay, battery, electronics and fingers." width="760"><br><sub><b>Fig. 64.</b> Exploded view: socket shell, wrist unit, palm with actuator bay, battery, electronics and fingers.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Images/07_prosthesis_customisation.png" alt="Customisation by hand size and finger length (all dimensions are parameters)." width="760"><br><sub><b>Fig. 65.</b> Customisation by hand size and finger length (all dimensions are parameters).</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Drawings/D1_Assembly_Top_Open.png" alt="Drawing D1: assembly, top view." width="760"><br><sub><b>Fig. 66.</b> Drawing D1: assembly, top view.</sub></p>

<p align="center"><img src="03_CAD_SolidWorks/Case2_Prosthesis_Concept/Drawings/D2_Finger_Detail.png" alt="Drawing D2: index finger kinematics." width="760"><br><sub><b>Fig. 67.</b> Drawing D2: index finger kinematics.</sub></p>

<p align="center"><img src="11_Results/07_Case2/01_finger_kinematics_statics.png" alt="Finger poses, tendon excursion and tendon tension for a 5 N fingertip force." width="860"><br><sub><b>Fig. 68.</b> Finger poses, tendon excursion and tendon tension for a 5 N fingertip force.</sub></p>

<p align="center"><img src="11_Results/07_Case2/02_case2_closed_loop.png" alt="Case 2 closed loop on real recording 182556 (simulation): the same supervisor and PID drive the spool of an assumed larger motor." width="860"><br><sub><b>Fig. 69.</b> Case 2 closed loop on real recording 182556 (simulation): the same supervisor and PID drive the spool of an assumed larger motor.</sub></p>

<p align="center"><img src="11_Results/07_Case2/03_multichannel_demo.png" alt="Proposed eight-electrode montage and the synthetic comparison of one channel with CSP. The synthetic accuracy is 0.68 for one channel against 0.98 and 1.00 for four and eight channels; it is not a performance estimate for real users." width="860"><br><sub><b>Fig. 70.</b> Proposed eight-electrode montage and the synthetic comparison of one channel with CSP. The synthetic accuracy is 0.68 for one channel against 0.98 and 1.00 for four and eight channels; it is not a performance estimate for real users.</sub></p>

## 13. MATLAB

[`04_MATLAB/Case1_Gripper`](04_MATLAB/Case1_Gripper) is a toolbox-free MATLAB and GNU Octave port of the EEG pipeline and the gripper closed loop. Mechanical constants are read from [`cad_parameters.json`](03_CAD_SolidWorks/cad_parameters.json), so MATLAB, Simulink and Python share the same numbers.

<p align="center"><img src="11_Results/05_Toolchain/01_matlab_workflow.png" alt="MATLAB workflow: from a recording to the jaw angle and force." width="860"><br><sub><b>Fig. 71.</b> MATLAB workflow: from a recording to the jaw angle and force.</sub></p>

| File | Purpose |
|---|---|
| `gripper_params.m` | Motor, gearbox, contact and CAD parameters; derives $J_{eq}$, $b_{eq}$ and $F_{max}$ |
| `gripper_closed_loop.m` | 1 kHz loop: supervisor, set-point shaper, PID, current-limited motor, compliant contact |
| `gripper_kinematics.m` | Closed-form contact angle, lever arm and force capability; plots the jaw geometry |
| `eeg_load_recording.m`, `eeg_quality.m`, `eeg_features.m` | Read a CSV recording, apply the quality gate, compute 13 features per 3 s window |
| `eeg_classify.m`, `eeg_load_model.m`, `eeg_decisions.m` | Nearest-centroid classifier exported from the Python model, debounced decisions |
| `run_eeg_pipeline.m` | Whole chain on a real recording (data to jaw angle and force) |
| `run_demo_scenario.m` | Scripted grasp and release scenario, compared with the Python reference |
| `test_features_vs_python.m` | Checks that the MATLAB features match the Python ones (difference below 1e-4) |
| `EEG_Realtime_Visualization_v2.m` | The team's original real-time EEG plot, kept for reference |

[`04_MATLAB/Case2_Prosthetic_Hand`](04_MATLAB/Case2_Prosthetic_Hand) has `prosthesis_params.m`, `prosthesis_kinematics.m`, `prosthesis_closed_loop.m`, `csp_demo.m` and `run_case2_all.m`. Guides: [Case 1](04_MATLAB/Case1_Gripper/Case1_MATLAB_Guide.pdf), [Case 2](04_MATLAB/Case2_Prosthetic_Hand/Case2_MATLAB_Guide.pdf).

**How to run:** open MATLAB (or Octave) in `04_MATLAB/Case1_Gripper` and run `run_demo_scenario` or `run_eeg_pipeline`. Figures appear on screen and in `results/`.

<p align="center"><img src="04_MATLAB/Case1_Gripper/results/scenario_matlab_vs_python.png" alt="Scripted grasp and release: MATLAB code (run in Octave) against the Python reference. The jaw angle and force curves coincide." width="860"><br><sub><b>Fig. 72.</b> Scripted grasp and release: MATLAB code (run in Octave) against the Python reference. The jaw angle and force curves coincide.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Gripper/results/gripper_kinematics_matlab.png" alt="Gripper kinematics computed by `gripper_kinematics.m`." width="860"><br><sub><b>Fig. 73.</b> Gripper kinematics computed by `gripper_kinematics.m`.</sub></p>

<p align="center"><img src="04_MATLAB/Case1_Gripper/results/pipeline_eeg_20261202_182556.png" alt="The whole MATLAB pipeline on recording 182556: signal, features, decisions, jaw angle and force." width="860"><br><sub><b>Fig. 74.</b> The whole MATLAB pipeline on recording 182556: signal, features, decisions, jaw angle and force.</sub></p>

> **Verification status.** The Case 1 scripts were run in **GNU Octave 8.4**. The peak force is 3.76 N in both the MATLAB code and the Python reference; the maximum difference is 1.6e-8 rad in jaw angle and 1.2e-4 N in force. The scripts were **not run in MATLAB itself**, and the classifier here is nearest-centroid, not the Random Forest.

## 14. Simulink and Simscape

[`05_Simulink_Simscape`](05_Simulink_Simscape) contains scripts that **build** the gripper model programmatically, so the model is reproducible and can be regenerated after any parameter change.

<p align="center"><img src="11_Results/05_Toolchain/02_simulink_workflow.png" alt="Build and run flow of the Simulink model: parameters, model builder, simulation, comparison with the Python reference." width="860"><br><sub><b>Fig. 75.</b> Build and run flow of the Simulink model: parameters, model builder, simulation, comparison with the Python reference.</sub></p>

| File | Purpose |
|---|---|
| `Case1_Gripper/build_gripper_model.m` | Creates the Simulink model: state input, target map, rate limiter, smoother, PID with clamping, voltage and current limits, electrical and mechanical equations, gearbox, object contact |
| `Case1_Gripper/gripper_workspace_params.m` | Loads the parameters and the PID gains into the base workspace |
| `Case1_Gripper/run_simulink_model.m` | Builds and runs the model with the scripted scenario and plots it against the Python reference |
| `Case1_Gripper/GripperDrive.ssc` | Simscape component: winding equation, jaw torque balance, contact spring and damper, mechanical stop |
| `Case2_Prosthetic_Hand/build_prosthesis_model.m` | Equivalent model for the prosthetic hand |

**Run order** in MATLAB with Simulink: `gripper_workspace_params`, then `build_gripper_model`, then `run_simulink_model`. Guides: [Case 1](05_Simulink_Simscape/Case1_Gripper/Case1_Simulink_Guide.pdf), [Case 2](05_Simulink_Simscape/Case2_Prosthetic_Hand/Case2_Simulink_Guide.pdf).

<p align="center"><img src="05_Simulink_Simscape/images/01_simulink_block_diagram.png" alt="Block diagram of the gripper Simulink model, as generated by `build_gripper_model.m`." width="860"><br><sub><b>Fig. 76.</b> Block diagram of the gripper Simulink model, as generated by `build_gripper_model.m`.</sub></p>

<p align="center"><img src="05_Simulink_Simscape/images/simulink_equivalent_vs_python.png" alt="A numerical equivalent of the Simulink block diagram compared with the Python model: the curves agree." width="860"><br><sub><b>Fig. 77.</b> A numerical equivalent of the Simulink block diagram compared with the Python model: the curves agree.</sub></p>

<p align="center"><img src="11_Results/05_Toolchain/03_simscape_explained.png" alt="Structure of the Simscape component `GripperDrive`: electrical winding, rotor and gear, jaw torque balance and contact." width="860"><br><sub><b>Fig. 78.</b> Structure of the Simscape component `GripperDrive`: electrical winding, rotor and gear, jaw torque balance and contact.</sub></p>

> **Verification status.** These files were **generated but not executed**, because no MATLAB or Simulink licence was available. The comparison figure above uses a Python implementation of the same block equations. The supervisor logic (watchdog, E-STOP, force ceiling) is not part of the Simulink model. The Case 2 model was also not run.

## 15. OpenSim musculoskeletal models

[`06_OpenSim`](06_OpenSim) holds three planar models: an index finger with its flexor (`index_finger_flexor.osim`), a pinch hand (`pinch_hand.osim`) and a hand with forearm (`hand_forearm.osim`), with their motions (`.mot`) and result figures. OpenSim [[19]](docs/REFERENCES.md#ref-19) [[30]](docs/REFERENCES.md#ref-30) with Thelen-type muscles [[31]](docs/REFERENCES.md#ref-31) [[18]](docs/REFERENCES.md#ref-18) answers the question: how much muscle force does a fingertip force need, and how much could a gripper save the user? Under the stated assumptions a **5 N pinch needs about 20 N from flexor digitorum profundus and 34 N from flexor pollicis longus**.

<p align="center"><img src="11_Results/05_Toolchain/04_opensim_workflow.png" alt="Workflow of the OpenSim analyses." width="860"><br><sub><b>Fig. 79.</b> Workflow of the OpenSim analyses.</sub></p>

<p align="center"><img src="06_OpenSim/images/06_finger_curl_filmstrip.png" alt="The index finger curling from extension to a fist; the tendon path is coloured by effort." width="860"><br><sub><b>Fig. 80.</b> The index finger curling from extension to a fist; the tendon path is coloured by effort.</sub></p>

<p align="center"><img src="06_OpenSim/images/01_finger_model_poses.png" alt="The OpenSim index-finger model in several postures." width="860"><br><sub><b>Fig. 81.</b> The OpenSim index-finger model in several postures.</sub></p>

<p align="center"><img src="06_OpenSim/images/02_moment_arms_and_effort.png" alt="Muscle moment arms and the effort needed for a 5 N fingertip force." width="860"><br><sub><b>Fig. 82.</b> Muscle moment arms and the effort needed for a 5 N fingertip force.</sub></p>

<p align="center"><img src="06_OpenSim/images/03_forward_dynamics.png" alt="Forward dynamics: flexor activation raised to 0.6 and released." width="860"><br><sub><b>Fig. 83.</b> Forward dynamics: flexor activation raised to 0.6 and released.</sub></p>

<p align="center"><img src="06_OpenSim/images/05_finger_posture_maps.png" alt="Tendon excursion, moment arms and posture-dependent pinch capability of the finger model." width="860"><br><sub><b>Fig. 84.</b> Tendon excursion, moment arms and posture-dependent pinch capability of the finger model.</sub></p>

<p align="center"><img src="06_OpenSim/images/04_pinch_motion_and_muscles.png" alt="Pinch motion: joint angles, pinch force and muscle forces." width="860"><br><sub><b>Fig. 85.</b> Pinch motion: joint angles, pinch force and muscle forces.</sub></p>

<p align="center"><img src="06_OpenSim/images/07_power_grasp_filmstrip.png" alt="Power grasp of the 40 mm object: open hand, closing, hold and release." width="860"><br><sub><b>Fig. 86.</b> Power grasp of the 40 mm object: open hand, closing, hold and release.</sub></p>

<p align="center"><img src="06_OpenSim/images/08_power_grasp_muscles.png" alt="Joint angles, pad force, muscle forces and effort per muscle for the power grasp." width="860"><br><sub><b>Fig. 87.</b> Joint angles, pad force, muscle forces and effort per muscle for the power grasp.</sub></p>

<p align="center"><img src="06_OpenSim/images/09_wrist_posture_effect.png" alt="Effect of the wrist posture on the muscle forces of the power grasp. The wrist stays near -3°, which is reported as found." width="860"><br><sub><b>Fig. 88.</b> Effect of the wrist posture on the muscle forces of the power grasp. The wrist stays near -3°, which is reported as found.</sub></p>

<p align="center"><img src="06_OpenSim/images/10_weak_hand_and_gripper_assist.png" alt="Muscle effort with reduced strength and with gripper assistance: the benefit of the assistive gripper for a weak hand." width="860"><br><sub><b>Fig. 89.</b> Muscle effort with reduced strength and with gripper assistance: the benefit of the assistive gripper for a weak hand.</sub></p>

## 16. The application (GUI, icon, EXE and outputs)

### 16.1 What it is
`08_GUI/start_application.py` is a standalone desktop application (PyQt5, matplotlib, NumPy, SciPy, scikit-learn [[37]](docs/REFERENCES.md#ref-37) [[38]](docs/REFERENCES.md#ref-38) [[39]](docs/REFERENCES.md#ref-39) [[40]](docs/REFERENCES.md#ref-40)) that runs the **whole chain for both devices without any hardware**. It exists so that a doctor, a supervisor or a classmate can see, test and understand the project in minutes without MATLAB, SolidWorks or OpenSim.

It has a welcome page, a main page with three tabs (Live, Results, About), English and Arabic interface, light and dark themes, adjustable font size and a settings dialog. The welcome page offers one start button per device.

<p align="center"><img src="docs/images/gui/welcome.png" alt="Welcome page: university, faculty and course identification, language and theme, and one Start button for each device." width="860"><br><sub><b>Fig. 90.</b> Welcome page: university, faculty and course identification, language and theme, and one Start button for each device.</sub></p>

### 16.2 How it works
Internally the application has three parts. The **Engine** holds the simulation: it receives EEG samples or manual decisions, passes them through the estimator and the supervisor and integrates the controller and the motor and device model at 1 kHz. The **main window** calls the Engine every 40 ms and redraws the drawing, the gauges, the table and the plots. The **export functions** write the stored history of the run to files.

**Data sources** (chosen in the left panel):

| Source | What it does |
|---|---|
| Manual states (no EEG) | Buttons Focused, Relaxed and Sleepy send decisions directly, so the device and the supervisor can be tried instantly |
| Recorded EEG (replay) | Plays one of the 21 real recordings (or any CSV) at 1x to 20x speed, through the real classifier |
| Serial port | Reads live samples from the Arduino (COM port and baud rate) |

**Controls:** Start, Pause, Reset; **Demo mode** (an automatic scenario: focus, relax, E-STOP, drowsy, signal lost, watchdog); **E-STOP** and **Signal lost** buttons; a switch to stop driving the device from the EEG; sliders for $K_p$, $K_i$, $K_d$ to change the PID live; and the export buttons.

**What you see:** the EEG state badge and supervisor mode, an animated drawing of the plant (jaws for Case 1, spool and fingers for Case 2) with the CAD picture beside it, gauges for force and position, signal quality, a live table (sampling rate, probabilities, confidence, target, position, force, motor current, voltage, simulation time), three plots (EEG, position, force) and an event console.

<p align="center"><img src="docs/images/gui/case1_demo_window.png" alt="Case 1 (assistive gripper) in demo mode at the end of the scenario: the state badge, the plant drawing and CAD view, the plots of EEG, jaw angle and force, the live table and the event console." width="900"><br><sub><b>Fig. 91.</b> Case 1 (assistive gripper) in demo mode at the end of the scenario: the state badge, the plant drawing and CAD view, the plots of EEG, jaw angle and force, the live table and the event console.</sub></p>

<p align="center"><img src="docs/images/gui/case2_demo_window.png" alt="Case 2 (prosthetic hand): the plant is the spool and tendon system, the force gauge shows total tendon tension and the closure gauge shows how closed the hand is." width="900"><br><sub><b>Fig. 92.</b> Case 2 (prosthetic hand): the plant is the spool and tendon system, the force gauge shows total tendon tension and the closure gauge shows how closed the hand is.</sub></p>

<p align="center"><img src="docs/images/gui/case1_replay_window.png" alt="Case 1 replaying a recorded EEG file (real data): the EEG plot is the real signal, the decoded states drive the device." width="900"><br><sub><b>Fig. 93.</b> Case 1 replaying a recorded EEG file (real data): the EEG plot is the real signal, the decoded states drive the device.</sub></p>

<p align="center"><img src="docs/images/gui/results.png" alt="Results tab: selected result figures of the project, so the main findings can be shown without leaving the application." width="860"><br><sub><b>Fig. 94.</b> Results tab: selected result figures of the project, so the main findings can be shown without leaving the application.</sub></p>

<p align="center"><img src="docs/images/gui/about.png" alt="About tab: project and supervisor details." width="860"><br><sub><b>Fig. 95.</b> About tab: project and supervisor details.</sub></p>

<p align="center"><img src="docs/images/gui/settings.png" alt="Settings dialog: language, theme and font size." width="600"><br><sub><b>Fig. 96.</b> Settings dialog: language, theme and font size.</sub></p>

### 16.3 Why an icon, and the installable EXE
A Windows program needs an icon to be recognised on the desktop, the taskbar and in the window title. The project icon is a **gear with an EEG wave inside**: the gear stands for the mechanical device and the wave for the brain signal. The file is `08_GUI/app_icon.ico` (and `.png`).

<p align="center"><img src="08_GUI/app_icon.png" alt="Application icon: a gear with an EEG wave" width="160"></p>

**Two versions of the application exist.**

| | Version 1: Python script | Version 2: stand-alone `.exe` |
|---|---|---|
| File | `08_GUI/start_application.py` | `Application.exe` (one single file) |
| Needs | Python 3 and `pip install -r software/requirements.txt` | Nothing; Windows 64 bit |
| Start | `python start_application.py` | Double-click the `.exe` |
| Size | About 2 MB of code plus the data folders | About 134 MB, one file |
| Where exports go | `08_GUI/exports` | `Documents/EEG_Hand_System/exports` |

The `.exe` is built **from the same source code** with PyInstaller by `08_GUI/build_exe.py`; it carries its own Python interpreter and all libraries, the trained model, the recordings and the result figures, so it can be copied to any Windows computer and started by double-clicking, with nothing to install. The first start takes 10 to 30 seconds because a single-file program unpacks itself.

**Where to find it.** The program (about 134 MB) is too large to keep inside the repository (GitHub refuses files over 100 MB), so it is published on the **Releases** page of the repository as `Application.exe`. The folder [`Application`](Application) explains how to download and start it. Anyone with access to the repository, including the supervisor, can download it from there. Windows SmartScreen may warn that the publisher is unknown, because the file is not digitally signed: click *More info* and then *Run anyway*.

**Download counter.** GitHub counts every download of a release file. The badge at the top of this page shows the total number of downloads of `Application.exe` (it works once the repository is public and a release exists), and the Releases page lists the number for each file. The same figure is available as `download_count` from `https://api.github.com/repos/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project/releases`. GitHub does not say who downloaded it, and a count is not the number of people who run the program.

**How it is built.** Build steps are in [`08_GUI/exe_build_kit/README_BUILD.txt`](08_GUI/exe_build_kit/README_BUILD.txt). The workflow [`.github/workflows/build-windows-exe.yml`](.github/workflows/build-windows-exe.yml) builds the program on a Windows machine at GitHub and attaches `Application.exe` to a release whenever a version tag is pushed (`git tag v3.0.0` then `git push origin v3.0.0`). The program tested here was built by `python build_exe.py` on Windows with Python 3.14 and started for 50 seconds without errors; no other test of the `.exe` was made.

### 16.4 What the application produces (outputs)
Every run is stored in memory and can be exported with one click. The files below were **produced by running this application** (demo mode and replay of a real recording) and are stored in [`docs/app_outputs`](docs/app_outputs).

| Button | File | Content |
|---|---|---|
| Export run (CSV + PNG) | `run.csv`, `plots.png`, `console.txt` | Every sample of the run (1 kHz integration, stored every 10 ms), the plots and the event log |
| Export Excel (.xlsx) | `run.xlsx` | Three sheets: **Data** (all samples), **Summary** (device, date, samples, duration, peaks, last supervisor mode) and **Plots** (the figure) |
| Export PDF report | `report.pdf` | A one-page A4 run report |

**The CSV file** has six columns: time `t_s` (s), jaw angle or spool angle `q_rad`, shaped reference `ref_rad`, target `target_rad`, force `force_N` (grip force in N for Case 1, total tendon tension for Case 2) and motor current `current_A`. The first rows of a Case 1 demo run:

```csv
t_s,q_rad,ref_rad,target_rad,force_N,current_A
1.2900,0.1553,0.3196,0.6000,0.0000,0.0363
1.3000,0.1667,0.3342,0.6000,0.0000,0.0387
1.3100,0.1783,0.3489,0.6000,0.0000,0.0373
1.3200,0.1902,0.3636,0.6000,0.0000,0.0367
1.3300,0.2023,0.3784,0.6000,0.0000,0.0324
```

Samples: [`case1_demo/run.csv`](docs/app_outputs/case1_demo/run.csv) and [`case2_demo/run.csv`](docs/app_outputs/case2_demo/run.csv), Excel files [`case1_demo/run.xlsx`](docs/app_outputs/case1_demo/run.xlsx) and [`case2_demo/run.xlsx`](docs/app_outputs/case2_demo/run.xlsx).

**The event log** (`console.txt`) lists every state change and supervisor mode with its time:

```text
[    1.0 s] EEG state: Focused
[    1.0 s] supervisor mode: GRASP
[    1.0 s] window quality: ok
[    6.0 s] EEG state: Relaxed
[    6.0 s] supervisor mode: OPEN
[    9.0 s] EEG state: Focused
[    9.0 s] supervisor mode: GRASP
[   13.1 s] supervisor mode: E-STOP
[   14.6 s] supervisor mode: GRASP
...
```

**The PDF report** has four parts: (1) run information and results (device, date, data source, recording, sampling rate, samples and duration, PID gains, peak position, peak force, mean force while holding, peak current, final position, maximum tracking error, number of state changes and time per state), (2) the signals of the run (EEG, position, force with state changes marked), (3) the CAD result view at rest and at the peak of the run, and (4) the event log. Before exporting, a dialog lets the user choose which logos and pictures to include. Open the PDFs: [Case 1 demo](docs/app_outputs/case1_demo/report.pdf), [Case 1 replay of real EEG](docs/app_outputs/case1_replay_real_eeg/report.pdf), [Case 2 demo](docs/app_outputs/case2_demo/report.pdf).

<p align="center"><img src="docs/app_outputs/case1_replay_real_eeg/report_preview.png" alt="Report produced by the application for Case 1, replaying the real recording eeg_20261202_171824: the real EEG signal, the jaw closing when the state becomes Focused and opening when it becomes Relaxed, the force reaching 3.76 N, and the event log." width="700"><br><sub><b>Fig. 97.</b> Report produced by the application for Case 1, replaying the real recording eeg_20261202_171824: the real EEG signal, the jaw closing when the state becomes Focused and opening when it becomes Relaxed, the force reaching 3.76 N, and the event log.</sub></p>

<p align="center"><img src="docs/app_outputs/case1_demo/report_preview.png" alt="Report for a Case 1 demo run: four grasp and release cycles, the E-STOP, drowsy release and signal-loss events." width="700"><br><sub><b>Fig. 98.</b> Report for a Case 1 demo run: four grasp and release cycles, the E-STOP, drowsy release and signal-loss events.</sub></p>

<p align="center"><img src="docs/app_outputs/case2_demo/report_preview.png" alt="Report for a Case 2 demo run: tendon tension and spool angle instead of grip force and jaw angle." width="700"><br><sub><b>Fig. 99.</b> Report for a Case 2 demo run: tendon tension and spool angle instead of grip force and jaw angle.</sub></p>

<p align="center"><img src="docs/app_outputs/case1_demo/plots.png" alt="The `plots.png` file of a Case 1 demo run." width="860"><br><sub><b>Fig. 100.</b> The `plots.png` file of a Case 1 demo run.</sub></p>

### 16.5 How the application was tested
A script operated the real window (buttons, sliders, check boxes and export functions) without a display and recorded what happened, for both devices. **All 24 test runs passed.**

| ID | Test | Expected | Result (Case 1) |
|---|---|---|---|
| T1 | Start-up and model loading | Engine starts, classifier loaded | Pass |
| T2 | Grasp command (Focused) | Closes, force below the 7 N ceiling | 0.577 rad, 90 % rise in 0.66 s, 3.67 N |
| T3 | Release (Relaxed) | Position and force return to zero | Pass |
| T4 | E-STOP | Force falls to zero within 2 s, stays while pressed, resumes after release | 0.00 N after 2 s |
| T5 | Signal lost | Supervisor goes fail-safe, device opens | Pass |
| T6 | Drive switched off | Decision shown, device does not move | Pass |
| T7 | Watchdog (no decisions for 2.5 s) | Device opens by itself | Pass |
| T8 | Live PID tuning | Lower $K_p$ gives slower closing | 90 % rise 0.61 s at 10.81, 2.29 s at 1.62 |
| T9 | Replay of a real recording | Plays to the end, decisions and motion produced | Pass |
| T10 | Export (CSV, PNG, Excel, PDF) | Four files written, PDF is one page | Pass |
| T11 | Language and theme | Arabic and English, light and dark render | Pass |

The test of Case 2 gave the same pass results (peak 126 N and 90 % rise in 1.81 s). The tests show that both devices respond correctly in simulation; they do not test a physical device.

## 17. Videos

Click a thumbnail to open the video (GitHub plays MP4 files in the file viewer). Total length of the set: about 6 minutes.

| | | |
|---|---|---|
| [<img src="docs/images/video_thumbs/11_Application_Demo_A_to_Z.jpg" width="280">](14_Videos/11_Application_Demo_A_to_Z.mp4)<br>**11 Application demo, A to Z** (2 min 25 s): welcome page, both devices, manual states, PID, E-STOP, replay of a real recording, demo mode, results, PDF export, language and theme | [<img src="docs/images/video_thumbs/01_Closed_Loop_Demo_182556.jpg" width="280">](14_Videos/01_Closed_Loop_Demo_182556.mp4)<br>**01 Closed-loop demo**: real recording 182556 driving the gripper through the supervisor and PID | [<img src="docs/images/video_thumbs/03_EEG_to_CAD_Gripper_Demo.jpg" width="280">](14_Videos/03_EEG_to_CAD_Gripper_Demo.mp4)<br>**03 EEG to CAD gripper**: EEG decisions moving the CAD gripper |
| [<img src="docs/images/video_thumbs/02_CAD_Turntable_and_Mechanism.jpg" width="280">](14_Videos/02_CAD_Turntable_and_Mechanism.mp4)<br>**02 CAD turntable and mechanism** | [<img src="docs/images/video_thumbs/04_Analog_Frontend_Simulation.jpg" width="280">](14_Videos/04_Analog_Frontend_Simulation.mp4)<br>**04 Analog front-end simulation** | [<img src="docs/images/video_thumbs/05_OpenSim_Hand_Pinch_Animation.jpg" width="280">](14_Videos/05_OpenSim_Hand_Pinch_Animation.mp4)<br>**05 OpenSim pinch** |
| [<img src="docs/images/video_thumbs/06_CAD_Assembly_Sequence.jpg" width="280">](14_Videos/06_CAD_Assembly_Sequence.mp4)<br>**06 CAD assembly sequence** | [<img src="docs/images/video_thumbs/07_Brain_State_to_Grip_Explained.jpg" width="280">](14_Videos/07_Brain_State_to_Grip_Explained.mp4)<br>**07 Brain state to grip, explained** | [<img src="docs/images/video_thumbs/08_OpenSim_Power_Grasp.jpg" width="280">](14_Videos/08_OpenSim_Power_Grasp.mp4)<br>**08 OpenSim power grasp** |
| [<img src="docs/images/video_thumbs/09_Integrated_EEG_CAD_Motor_OpenSim.jpg" width="280">](14_Videos/09_Integrated_EEG_CAD_Motor_OpenSim.mp4)<br>**09 Integrated EEG, CAD, motor and OpenSim** | [<img src="docs/images/video_thumbs/10_Case2_Prosthetic_Hand_EEG_OpenSim.jpg" width="280">](14_Videos/10_Case2_Prosthetic_Hand_EEG_OpenSim.mp4)<br>**10 Case 2 prosthetic hand with EEG and OpenSim** | |

The integrated videos combine CAD cut-aways and OpenSim frames; they are not SolidWorks or Simulink screen recordings.

## 18. Summary of the paper: what we did

The [technical report](12_Report/Technical_Report.pdf) (full) and the [IEEE-format paper](12_Report/IEEE_Paper.pdf) (short) document the work. In short:

1. **We audited real EEG data.** 21 recordings from the built acquisition hardware (19 usable, 41 min) showed a 37 Hz effective sampling rate, a 50 Hz mains alias at 13 Hz and 10 mV quantisation, and led to firmware v2.
2. **We built a classification pipeline** with a quality gate, 13 scale-free features and a Random Forest that reproduces k-means pseudo-labels with 98.4 % accuracy, evaluated against baselines, with its limits stated.
3. **We designed a supervised controller**: a three-window debounce, watchdog, E-STOP, 7 N force ceiling, shaper and PID, verified by 47 scripted checks (46 pass, 1 documented limitation).
4. **We derived a mathematical model** of the gripper (motor, gear train, contact, kinematics, statics) with closed-form equations that match the CAD, the MATLAB code and the simulation.
5. **We developed the CAD four times** (V1 to V4, 123 g to 318.6 g), each version driven by a problem found in the previous one, down to a series-elastic coupler that lowers the stiff-object force peak from 24 N to 7.5 N in simulation.
6. **We related the device to the human hand** with OpenSim finger, pinch and hand-forearm models (a 5 N pinch needs about 20 N and 34 N of flexor force).
7. **We outlined Case 2**, a tendon-driven prosthetic hand with its own model, MATLAB code, Simulink generator, 21-part CAD and the case for multichannel EEG and EMG.
8. **We built a standalone application** (and a Windows EXE) that runs everything without hardware and exports CSV, Excel, PNG and a one-page PDF report, and tested it with 24 passing runs.

Details and equations: [Mathematical model](docs/MATHEMATICAL_MODEL.md). Sources: [References](docs/REFERENCES.md).

## 19. Key results

| Item | Result |
|---|---|
| Recordings | 21 recorded, 19 usable (41 min), 2,306 windows |
| Effective sampling rate | 37 Hz (mains aliases to 13 Hz) |
| Classifier self-consistency | 98.4 % (leave-recordings-out, pseudo-labels); majority baseline 80.4 % |
| PID margins | Phase margin about 82°, gain margin about 54 dB |
| Safety checks | 46 of 47 pass, 1 documented limitation |
| Force ceiling | 7 N (capability 10.83 N) |
| Stiff-object force peak | 24 N (V3) reduced to 7.5 N (V4, series elastic) |
| Mass | 123 g, 159 g, 236 g, 318.6 g (V1 to V4) |
| MATLAB vs Python peak force | 3.76 N in both |
| 5 N pinch, muscle force estimate | about 20 N (FDP), about 34 N (FPL) |
| Case 2 tendon requirement | 148 N total, spool torque 1.11 N·m |
| Application tests | 24 of 24 runs pass |

## 20. Getting started and updating the repository

**Requirements:** Python 3.10 or newer.

```bash
git clone https://github.com/pikachu8240/Develop-EEG-Brain-Control-Gripper-Project.git
cd Develop-EEG-Brain-Control-Gripper-Project
pip install -r 08_GUI/software/requirements.txt
python 08_GUI/start_application.py
```

Keep the whole `08_GUI` folder together and the project folder structure unchanged, because the application loads the model, CAD frames, recordings and results from it.

**MATLAB or Octave:** open `04_MATLAB/Case1_Gripper` and run `run_demo_scenario` or `run_eeg_pipeline`.

**Hardware:** open `01_Hardware/Firmware/EEG_Acquisition_v2/EEG_Acquisition_v2.ino` in the Arduino IDE with the Adafruit ADS1X15 library.

**Tests:** the core signal, feature, controller and simulation functions have unit tests (no hardware needed):

```bash
cd 08_GUI
pip install pytest
python -m pytest tests -q
```

**Analysis scripts:** the figures and tables in the technical report were produced by analysis and report-generation scripts (for example the cleaning study, the safety-check suites, the kinematics check and the report builders). Those scripts are not part of this repository. The results they produced are included as images and CSV files under `11_Results` and `docs`, so every number in the report can still be checked against the included data.

**Updating:** edit files in place, then

```bash
git add -A
git commit -m "Describe the change"
git push
```

## 21. Limitations

- Only the EEG acquisition chain is physical hardware. The gripper, the prosthetic hand and the muscle models are simulations; no patient, clinical trial or physical gripper exists in this work.
- Labels are k-means pseudo-labels, so accuracy measures self-consistency, not validity of the decoded state.
- Part of the cluster structure follows mains interference and session effects.
- Firmware v2 has not been tested on a board.
- Motor, gearbox, contact-stiffness and muscle parameters are design assumptions.
- The MATLAB code was verified in Octave only; the Simulink and Simscape models and the SolidWorks files were generated but not opened in those programs.
- The OpenSim models are planar and simplified; their forces indicate orders of magnitude.
- V4 and Case 2 are concept designs; the Case 2 EEG analysis used synthetic data and no EMG or multichannel EEG was recorded.
- A real device would need electrical isolation, redundant sensing and a hardware emergency stop, and any test with users needs medical supervision and ethical approval.
- This is **not a medical device**.

## 22. Related work: does a project like this already exist?

Yes, parts of it do. EEG-controlled robotic hands and EEG-driven rehabilitation devices are an active field, from student builds to an FDA-cleared product. This section says what exists, based on the sources below (checked in December 2026 from their abstracts or publisher pages; the search was not a systematic review), and where this project stands.

| Kind | Work | What it does | How it relates to this project |
|---|---|---|---|
| Low-cost build | [Cutipa-Puma et al., HardwareX 2023](https://doi.org/10.1016/j.ohx.2023.e00439) [[43]](docs/REFERENCES.md#ref-43) | Low-cost transradial hand prosthesis controlled by EEG signals, with an apparent haptic sense | Same idea as our Case 2 (EEG-driven hand). It is an open-hardware build; our work adds a supervisor, force control and a musculoskeletal analysis, but has no built hand |
| Low-cost build | [BIONIX, arXiv 2025](https://arxiv.org/abs/2512.16929) [[44]](docs/REFERENCES.md#ref-44) | NeuroSky headset (blink detection) opens or closes the fingers; an EMG channel moves the elbow; about USD 240 in parts | Shows that hybrid EEG and EMG is a practical low-cost route, which is what we propose for Case 2 |
| Student model | [Ruşanu et al., IEEE EHB 2019](https://doi.org/10.1109/EHB47216.2019.8970050) [[45]](docs/REFERENCES.md#ref-45) | Voluntary eye blinks from a NeuroSky Mindwave Mobile headset move four fingers of a robotic hand (Arduino Uno, LabVIEW) | Closest in spirit to a course project. It uses blink artefacts; we use the spectral state of the EEG |
| Low-cost build | [Torad et al., IJISD 2024](references/Torad_2024_Brain_Controlled_Robotic_Arm_Using_EEG_IJISD.pdf) | Brain-controlled robotic arm using EEG (kept in this repository as additional reading) | See the [comparison](references/README.md) |
| Clinical trial | [Frolov et al., Front. Neurosci. 2017](https://doi.org/10.3389/fnins.2017.00400) [[46]](docs/REFERENCES.md#ref-46) | Randomised multicentre trial, 74 stroke patients, motor-imagery BCI with a hand exoskeleton, 10 sessions; the BCI group improved the ARAT grasp score | Evidence that EEG-driven hand devices can help after stroke. Our system is not clinically tested |
| Clinical pilot | [Bundy et al., Stroke 2017](https://doi.org/10.1161/STROKEAHA.116.016304) [[47]](docs/REFERENCES.md#ref-47) | 10 chronic stroke patients used a contralesional BCI exoskeleton at home for 12 weeks; mean gain of 6.2 ARAT points | Same remark |
| Product | [Neurolutions IpsiHand, FDA De Novo DEN200046](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN200046.pdf) [[48]](docs/REFERENCES.md#ref-48) | EEG-driven upper-extremity powered exerciser, cleared on 23 April 2021 | Shows the regulatory path of such a device and its multi-electrode approach |
| Products | g.tec recoveriX, Myomo MyoPro, Neofect Smart Glove | EEG-based neurorehabilitation, EMG-controlled arm brace, sensor glove | Mentioned in the report as the commercial landscape |

### What the other projects do not show, and where we are weaker

- The low-cost builds above report a working demonstration, mostly from a headset output (blink, attention or a few commands) to finger servos. From their abstracts, none describes a force-control loop, a supervisor with a watchdog and E-STOP, a published safety-check suite, a CAD development in several versions or a musculoskeletal analysis. This project adds these, but only in simulation.
- The clinical work uses motor imagery with many electrodes and weeks of training. This project uses **one** channel and a coarse attention state, labelled with k-means pseudo-labels, so its classification accuracy cannot be compared with those studies.
- Everything except the EEG acquisition hardware is simulated. No gripper was built and no patient was tested.

### Ideas that follow from this comparison

1. Record labelled sessions (rest and concentration blocks with a marker) so that the classifier no longer depends on pseudo-labels.
2. Add a second and third electrode, or an EMG channel, as in BIONIX and in our Case 2 proposal.
3. Build the Case 1 gripper (the V4 design is printable) and replace the simulated force with a force-sensor reading.
4. Compare the three-state interface with a blink or motor-imagery command on the same data.

## 23. References

The references cited in the report and the paper are numbered **[1] to [48]** and are listed with names and hyperlinks on a separate page: **[docs/REFERENCES.md](docs/REFERENCES.md)**. Citations in this README, such as [[15]](docs/REFERENCES.md#ref-15), link to the matching entry. Related papers kept with the project are in [`references`](references), with a comparison to this work.

## 24. Authors and supervision

- **Prepared by:** Ahmed Essam Yahia Hallawa
- **Supervisor:** Dr. Muhammed Gaafar
- Department of Mechatronics Engineering, Faculty of Engineering, Benha University
- Course: Biomechatronics (MAM 433)

## 25. License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Ahmed Essam Yahia Hallawa. The software is provided as is, as an academic prototype and not as a medical device. Third-party papers in [`references`](references) remain the property of their publishers and authors.
