# Risk management

The risks of both devices were analysed with the process of ISO 14971:2019: hazard, foreseeable cause, harm, severity, probability, risk control and the risk that remains. Severity S runs from 1 (discomfort) to 5 (death or permanent injury), probability P from 1 (very unlikely) to 5 (frequent). The risk index is S x P: 1 to 4 acceptable, 5 to 9 reduce as far as possible, 10 or more not acceptable. The values are the judgement of the team for a supervised prototype; they are not measured failure rates. No device was submitted to the FDA or to a notified body, and no certification is claimed.

## Hazards of both cases

| No. | Hazard | Cause | Harm | Risk before (S x P) | Risk control | Risk after | Evidence |
|---|---|---|---|---|---|---|---|
| H1 | Battery fire or explosion | Short circuit, overcharge, deep discharge, crushed Li-ion cell | Burns | 5 x 3 = 15 | Fuse and main switch; battery voltage measured, hand opens below 9 V; never charge while worn. Required before use: protected pack with BMS certified to IEC 62133-2 and UN 38.3, hard enclosure | 5 x 1 = 5 | Low battery check in simulation; BMS and pack tests not done |
| H2 | Electric shock through the electrodes | Mains voltage reaching the person through a laptop charger or the USB cable | Shock, cardiac effect | 5 x 2 = 10 | EEG amplifier on its own batteries; laptop runs without charger while electrodes are worn (instruction). Required before use: USB isolator (2 x MOPP) and leakage current test of IEC 60601-1 | 5 x 1 = 5 | Instruction in program and report; leakage not measured |
| H3 | Too much force on a finger or object | Control error, stiff object, wrong force sensor | Pain, strain or injury of a weak finger | 4 x 3 = 12 | Force limit per finger (3 N Case 1, 7 N Case 2), contact brake, motor current limit in hardware (DRV8871), force can only be lowered by the user | 4 x 1 = 4 | Simulation: 2.9 N maximum, stiff object and sensor error checks passed |
| H4 | Unintended movement | Muscle twitch, noise, wrong EEG classification | Injury, dropped or crushed object | 4 x 3 = 12 | Thresholds with hysteresis, confirmation time of at least 0.15 s, three agreeing EEG windows, Sleepy opens the hand, E-STOP | 4 x 2 = 8 | Twitch of 0.12 s and 60 s of rest never close the hand (simulation) |
| H5 | Signal lost or electrode off | Loose electrode, broken cable | Hand stays closed | 3 x 4 = 12 | Detection of a lost signal, watchdog of 2.5 s: the hand opens | 3 x 1 = 3 | Passed in simulation and on emulated boards |
| H6 | Sensor failure | Broken force sensor wire, stuck position sensor | Uncontrolled force or travel | 4 x 2 = 8 | Range check of every sensor; fault state opens the hand until E-STOP reset | 4 x 1 = 4 | Passed in simulation |
| H7 | Controller or computer stops | Program crash, USB unplugged, board reset | Hand keeps its last command | 3 x 3 = 9 | Board has its own supervisor and watchdog; stops without data from the computer; no jump after restart; end switches | 3 x 1 = 3 | Passed in simulation and tests of the board programs |
| H8 | Pinching, skin pressure and heat | Cables, linkages, hot motor or driver, long wear | Skin injury, burns | 3 x 3 = 9 | Current limit; travel limited by end switches. Required before use: covers over linkages, padding, surface temperature test (IEC 60601-1: 43 °C for long contact), 20 min wear limit | 3 x 2 = 6 | Design review only |
| H9 | Skin reaction | Electrode gel, printed plastic, glove material | Irritation, allergy | 2 x 3 = 6 | Required before use: materials tested to ISO 10993-5 and -10, skin check before and after | 2 x 2 = 4 | Not tested |
| H10 | Wrong program or settings on the board | Wrong case chosen, interrupted installation, extreme settings | Wrong movement | 4 x 2 = 8 | Program checked by reading it back; board reports its case and version; motors stay off until calibrated; settings limited to safe ranges | 4 x 1 = 4 | Automatic tests of installation and settings |
| H11 | Electromagnetic interference | Mains noise, phone, motors | Wrong signal and movement | 3 x 3 = 9 | Averaging, envelope filter, separate supply of the amplifier. Required before use: EMC test IEC 60601-1-2 | 3 x 2 = 6 | Mains alias found and removed in the data audit |
| H12 | Use error | Misread state, wrong donning, user cannot reach the stop | Delayed reaction, injury | 3 x 3 = 9 | Clear Connected and mode display, guided set-up, large E-STOP on every page and on the board, assistant. Required before use: usability study IEC 62366-1 | 3 x 2 = 6 | No user study |

## Case 1: hand exoskeleton

### United States

For the United States we identified the applicable rules, a probable class, the consensus standards and the hazards of the hand exoskeleton, built the controls into the design and the software, and verified the logic in simulation.

| Topic | Applies |
|---|---|
| Regulator | US Food and Drug Administration (FDA), Center for Devices and Radiological Health |
| Quality system | 21 CFR Part 820 (QMSR, in force since 2 February 2026), which includes ISO 13485:2016 |
| Risk management | ISO 14971:2019 (FDA recognized consensus standard) |
| Electrical safety and EMC | ANSI AAMI ES60601-1, IEC 60601-1-2, IEC 60601-1-11 (home use) |
| Software | IEC 62304; FDA guidance on software in medical devices and on cybersecurity |
| Battery | IEC 62133-2, UN 38.3 |
| Skin contact | ISO 10993-1 |
| Probable classification | Hand exoskeleton for a weak hand: a powered orthosis. The powered exoskeleton regulation 21 CFR 890.3480 (class II, product code PHL, 510(k)) covers lower limbs only; limb orthoses are under 21 CFR 890.3475 (class I). The class of a powered, biosignal-driven hand orthosis would have to be confirmed with the FDA (513(g) request) |

### Europe

For Europe we classified the exoskeleton provisionally as class IIa under the MDR, mapped the hazards to EN ISO 14971 and EN IEC 80601-2-78 and listed the tests a notified body would require.

| Topic | Applies |
|---|---|
| Law | Regulation (EU) 2017/745 on medical devices (MDR), General Safety and Performance Requirements of Annex I, CE marking |
| Quality system | EN ISO 13485 |
| Risk management | EN ISO 14971 with the requirement of the MDR to reduce risks as far as possible |
| Electrical safety and EMC | EN 60601-1, EN 60601-1-2, EN 60601-1-11 |
| Software and usability | EN 62304, EN 62366-1 |
| Battery | EN 62133-2, UN 38.3, Regulation (EU) 2023/1542 on batteries |
| Skin contact | EN ISO 10993-1 |
| Probable classification | Active therapeutic device that administers energy to the body: class IIa by Rule 9 of Annex VIII (the software that controls it takes the same class). A notified body is required |
| Particular standard | EN IEC 80601-2-78 (medical robots for rehabilitation, assessment, compensation or alleviation), EN ISO 22523 (external orthoses) |

## Case 2: prosthetic hand

### United States

For the United States we found that hand and wrist prosthetic components are class I and exempt from 510(k), and still applied the same hazard analysis, force limits and fault handling.

| Topic | Applies |
|---|---|
| Regulator | US Food and Drug Administration (FDA), Center for Devices and Radiological Health |
| Quality system | 21 CFR Part 820 (QMSR, in force since 2 February 2026), which includes ISO 13485:2016 |
| Risk management | ISO 14971:2019 (FDA recognized consensus standard) |
| Electrical safety and EMC | ANSI AAMI ES60601-1, IEC 60601-1-2, IEC 60601-1-11 (home use) |
| Software | IEC 62304; FDA guidance on software in medical devices and on cybersecurity |
| Battery | IEC 62133-2, UN 38.3 |
| Skin contact | ISO 10993-1 |
| Probable classification | Powered hand and wrist components: 21 CFR 890.3420, external limb prosthetic component, class I, 510(k) exempt (product codes KFW, KGH). Only a whole arm with powered elbow or shoulder falls under 21 CFR 890.3450 (class II, product code PAE) |

### Europe

For Europe we classified the prosthetic hand provisionally as class I under the MDR, referred it to EN ISO 22523 and listed the tests needed before a declaration of conformity.

| Topic | Applies |
|---|---|
| Law | Regulation (EU) 2017/745 on medical devices (MDR), General Safety and Performance Requirements of Annex I, CE marking |
| Quality system | EN ISO 13485 |
| Risk management | EN ISO 14971 with the requirement of the MDR to reduce risks as far as possible |
| Electrical safety and EMC | EN 60601-1, EN 60601-1-2, EN 60601-1-11 |
| Software and usability | EN 62304, EN 62366-1 |
| Battery | EN 62133-2, UN 38.3, Regulation (EU) 2023/1542 on batteries |
| Skin contact | EN ISO 10993-1 |
| Probable classification | External powered prosthesis: class I by Rule 1 or Rule 13 if it is regarded as not exchanging energy with the body; the classification must be confirmed. The manufacturer declares conformity |
| Particular standard | EN ISO 22523 (external limb prostheses), EN ISO 10328 as a guide for structural tests |

## Safety tests: done and still needed

| Test | Standard | State in this project |
|---|---|---|
| Functional safety: E-STOP, lost signal, watchdog, sensor faults, force limit | ISO 14971, IEC 60601-1 | Done in simulation: 44 of 44 checks passed; repeated by the program tests of the boards |
| Board programs and installation | IEC 62304 | Automatic tests on a computer and on board emulators; no real board |
| Leakage current, dielectric strength, temperature, mechanical strength | IEC 60601-1 | Not done: needs the built device and a test laboratory |
| Electromagnetic emission and immunity | IEC 60601-1-2 | Not done |
| Battery: overcharge, short circuit, crush, temperature, transport | IEC 62133-2, UN 38.3 | Not done: use a pack that is already certified |
| Rehabilitation robot: limits of force, speed and range, unintended motion | IEC 80601-2-78 (Case 1) | Limits designed and simulated; not tested on hardware |
| Prosthesis: static and cyclic load | ISO 22523, ISO 10328 (Case 2) | Not done |
| Biocompatibility of skin contact | ISO 10993-5, -10 | Not done |
| Usability with users | IEC 62366-1 | Not done |
| Clinical evaluation | MDR Annex XIV; FDA where required | Not done: no test on persons was made |

## Sources

- [ISO 14971:2019](https://www.iso.org/standard/72704.html)
- [21 CFR 890.3420](https://www.law.cornell.edu/cfr/text/21/890.3420)
- [21 CFR 890.3450](https://www.law.cornell.edu/cfr/text/21/890.3450)
- [FDA product classification (openFDA)](https://open.fda.gov/apis/device/classification/)
- [FDA QMSR](https://www.fda.gov/medical-devices/postmarket-requirements-devices/quality-management-system-regulation-qmsr)
- [Regulation (EU) 2017/745](https://eur-lex.europa.eu/eli/reg/2017/745/oj)
- [IEC 80601-2-78](https://www.iso.org/standard/68474.html)
- [IEC 62133-2 (FDA recognition)](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfstandards/detail.cfm?standard__identification_no=46161)
