# Which folder belongs to which case

Both cases share the same signals, supervisor and application. The folder names are numbered and must stay as they are, because the application and the links load files from them.

## Shared by both cases

| Folder | Content |
|---|---|
| `01_Hardware` | Proteus circuit of the EEG front end (the real, built part) and the ESP32 board for both cases |
| `Codes/Test_on_PC` | Tests of the four ESP32 programs on a PC |
| `02_Test_Pictures` | Photos of the real hardware and the bench tests |
| `08_GUI` | The application (both cases in one program), the `software/eegbio` package, the unit tests |
| `09_Data` | The 21 raw EEG recordings and the processed features |
| `10_Mechatronics_Simulation` | Closed-loop runs of both cases and the safety checks |
| `11_Results/01` to `06` | Classification, control, safety, data audit, EMG |
| `12_Report`, `13_Presentation` | Technical report, IEEE-format paper, presentation |
| `14_Videos` 01, 08 | EEG front end, application |
| `Application` | How to download the Windows program |
| `docs`, `references` | Mathematical model, reference list, application outputs, related paper |

## Case 1: hand exoskeleton (HERO)

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/Case1_Hand_Exoskeleton` | HERO CAD files (SolidWorks, STEP, STL), EMG pod, drawings, images, licence note |
| `Codes/Case1_Hand_Exoskeleton/EEG` and `/EMG` | One ESP32 program each |
| `04_MATLAB/Case1_Hand_Exoskeleton/EEG` and `/EMG` | One MATLAB file each, with results |
| `06_OpenSim/Case1_Hand_Exoskeleton/EEG` and `/EMG` | Model, script, motion and results |
| `08_GUI/models3d/case1.npz`, `08_GUI/cad_frames` | 3D model of the application, pictures of the PDF report |
| `11_Results/07_Case1_Exoskeleton` | Result figures |
| `14_Videos` 02, 03, 04 | EEG control, EMG control, CAD |

## Case 2: prosthetic hand

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/Case2_Prosthetic_Hand` | Original assembly, parts, assemblies, drawings, images |
| `Codes/Case2_Prosthetic_Hand/EEG` and `/EMG` | One ESP32 program each |
| `04_MATLAB/Case2_Prosthetic_Hand/EEG` and `/EMG` | One MATLAB file each, with results |
| `06_OpenSim/Case2_Prosthetic_Hand/EEG` and `/EMG` | Model, script, motion and results |
| `08_GUI/models3d/case2.npz`, `08_GUI/cad_frames_case2` | 3D model of the application, pictures of the PDF report |
| `11_Results/08_Case2_Prosthetic_Hand` | Result figures |
| `14_Videos` 05, 06, 07 | CAD, EEG control, EMG control |
