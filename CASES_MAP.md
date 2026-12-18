# Which folder belongs to which case

The project has two cases that share the same EEG chain. This map says where everything lives, so that each case can be edited on its own. The folder names are numbered and must stay as they are, because the application and the README links load files from them.

## Shared by both cases (EEG chain, data, application, documents)

| Folder | Content |
|---|---|
| `01_Hardware` | Proteus circuit of the analogue front end and the Arduino firmware (the real, built part) |
| `02_Test_Pictures` | Photos of the real hardware and bench tests |
| `09_Data` | The 21 raw EEG recordings and the processed feature table |
| `10_Mechatronics_Simulation` | Closed-loop logs and the PID gains |
| `Application` | Download instructions for `Application.exe`, the single-file Windows program (the .exe itself is on the Releases page because of its size) |
| `08_GUI` | The application (Case 1 and Case 2 in one program), `software/eegbio` package, unit tests in `tests` |
| `11_Results/01_Classification`, `03_Safety`, `04_Data_and_Signals`, `05_Toolchain` | Figures for classification, safety checks, data audit and tool flows |
| `12_Report`, `13_Presentation` | Technical report, IEEE paper, presentation |
| `docs`, `references` | Mathematical model, reference list, application outputs, related papers |

## Case 1: assistive gripper (intact limb, stroke or weak hand)

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/V1_Initial_Design` to `V4_Improved_Design`, `Design_Evolution` | Four CAD designs and their comparison |
| `04_MATLAB/Case1_Gripper` | MATLAB and Octave code of the gripper, controller and EEG pipeline |
| `05_Simulink_Simscape/Case1_Gripper` | Simulink and Simscape generator scripts |
| `06_OpenSim` | Musculoskeletal models of pinch and power grasp, with and without gripper assistance |
| `11_Results/02_Control_PID`, `06_Kinematics` | PID and kinematics figures |
| `08_GUI/cad_frames` | CAD frames used by the application |
| `14_Videos` 01, 02, 03, 05, 06, 08, 09 | Closed loop, CAD, OpenSim and integration videos |

## Case 2: prosthetic hand (forearm amputation, concept)

| Folder | Content |
|---|---|
| `03_CAD_SolidWorks/Case2_Prosthesis_Concept` | Hand CAD, drawings and exports |
| `04_MATLAB/Case2_Prosthetic_Hand` | Tendon-driven hand model |
| `05_Simulink_Simscape/Case2_Prosthetic_Hand` | Simulink generator script (not run) |
| `11_Results/07_Case2` | Case 2 figures |
| `08_GUI/cad_frames_case2` | CAD frames used by the application |
| `14_Videos` 10 | Case 2 video |

Videos 04 (analogue front end), 07 (brain state to grip) and 11 (application demonstration) cover both cases.
