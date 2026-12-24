# Which folder belongs to which case

> Back to the [project README](../README.md) or the [index](00_INDEX.md).

Both cases share the same signals, supervisor and application. The numbers in the folder names must stay as they are, because the application and the links load files from them.

## Shared by both cases

| Folder | Content |
|---|---|
| `Application` | `Application.exe` and example outputs |
| `01_Hardware` | EEG front end (the real, built part), ESP32 board, Arduino boards |
| `02_Real_Test_Pictures` | Photos of the real tests: `Hardware` and `Software` |
| `08_GUI` | Source of the application |
| `09_Data` | 21 raw EEG recordings and the processed features |
| `11_Results/01` to `05` | Classification, control, safety, data and signals, EMG |
| `12_Report`, `13_Presentation` | Technical report, IEEE paper, presentation |
| `14_Videos/Final_Project`, `Application`, `Hardware_Simulation` | Complete project with voice-over, walkthrough of the program, EEG front end |
| `Codes/Other_Boards`, `Codes/Test_on_PC` | Program for any other board; tests of the board programs on a PC |
| `Documentation_MD`, `references` | Guides, equations, reference list, related paper |

## Case 1: hand exoskeleton (HERO)

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/Case1_Hand_Exoskeleton` | CAD files, drawings (PDF and images), `EMG_Sensor_Unit` |
| `Codes/Case1_Hand_Exoskeleton/EEG` and `/EMG` | One program for the ESP32 and one for the Arduino boards |
| `04_MATLAB/Case1_Hand_Exoskeleton/EEG` and `/EMG` | One MATLAB file each, its code as PDF, results |
| `06_OpenSim/Case1_Hand_Exoskeleton/EEG` and `/EMG` | Model, input data, results, documentation as PDF |
| `10_Mechatronics_Simulation/Case1_Hand_Exoskeleton` | Closed-loop runs, 22 safety checks, explanation as PDF |
| `11_Results/06_Case1_Exoskeleton` | Result figures |
| `14_Videos/Case1_Hand_Exoskeleton` | EEG control, EMG control, CAD, EMG sensor unit |
| `08_GUI/software/models3d/case1.npz`, `08_GUI/cad_frames/Case1_Hand_Exoskeleton` | 3D model and pictures used by the application |
| `Application/Example_Outputs/Case1_EEG` and `Case1_EMG` | Files exported by the application |
| `Images` | The same pictures sorted by topic |

## Case 2: prosthetic hand

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/Case2_Prosthetic_Hand` | CAD files, drawings (PDF and images), `EMG_Sensor_Unit` |
| `Codes/Case2_Prosthetic_Hand/EEG` and `/EMG` | One program for the ESP32 and one for the Arduino boards |
| `04_MATLAB/Case2_Prosthetic_Hand/EEG` and `/EMG` | One MATLAB file each, its code as PDF, results |
| `06_OpenSim/Case2_Prosthetic_Hand/EEG` and `/EMG` | Model, input data, results, documentation as PDF |
| `10_Mechatronics_Simulation/Case2_Prosthetic_Hand` | Closed-loop runs, 22 safety checks, explanation as PDF |
| `11_Results/07_Case2_Prosthetic_Hand` | Result figures |
| `14_Videos/Case2_Prosthetic_Hand` | EEG control, EMG control, CAD, EMG sensor unit |
| `08_GUI/software/models3d/case2.npz`, `08_GUI/cad_frames/Case2_Prosthetic_Hand` | 3D model and pictures used by the application |
| `Application/Example_Outputs/Case2_EEG` and `Case2_EMG` | Files exported by the application |
| `Images` | The same pictures sorted by topic |
