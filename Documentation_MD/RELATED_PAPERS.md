# Related paper

> Back to the [project README](../README.md) or the [index](00_INDEX.md).


Paper kept with the project for background and comparison.

| File | Citation | Relevance |
|---|---|---|
| [Torad_2024_Brain_Controlled_Robotic_Arm_Using_EEG_IJISD.pdf](../references/Torad_2024_Brain_Controlled_Robotic_Arm_Using_EEG_IJISD.pdf) | M. Torad, M. Samir, A. Mohamed, Y. Mohamed, A. Mohamed, M. Tarek, M. Mostafa, "Brain-Controlled Robotic Arm System Using EEG Signal," *International Journal of Industry and Sustainable Development (IJISD)*, vol. 5, no. 2 (Special Issue), pp. 120-130, Aug. 2024. | Same application area (EEG-controlled assistive and prosthetic devices). It is a larger 12-DOF low-cost arm with an EEG helmet, ESP32 and Raspberry Pi, reporting preliminary results only. This project instead focuses on a single-channel EEG chain, a hand exoskeleton, a prosthetic hand, a safety supervisor and simulation. Useful for related work, cost comparison and actuator-selection methodology. |

## How it relates to this project

| Aspect | Torad et al. (2024) | This project |
|---|---|---|
| Target device | 12-DOF humanoid arm (7 arm + 5 finger DOF) | Hand exoskeleton for a weak hand (Case 1, HERO design) and prosthetic hand (Case 2) |
| EEG acquisition | Commercial-style dry-electrode helmet | Own single-channel chain: AD620, TL072, ADS1115; ESP32 or Arduino in the new design |
| Processing | ESP32 to Raspberry Pi, machine learning | Python and MATLAB: Random Forest or nearest centroid, simulated EMG channel, safety supervisor, PID |
| Evidence | Preliminary results and budget table | Safety checks, PID analysis, OpenSim muscle-force estimates |
| Overlap | EEG to controller to actuators, 3D-printed PLA parts, SolidWorks design, kinematics | Same overall idea at smaller scope |
