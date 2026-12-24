# Application guide

> Back to the [project README](../README.md) or the [index](00_INDEX.md).

## Start

1. Open the folder [`Application`](../Application) and double-click **`Application.exe`** (Windows, 64 bit, 83 MB).
2. The first start takes 10 to 30 seconds, because the program unpacks itself.
3. If Windows shows *Windows protected your PC*, click **More info**, then **Run anyway**. The file is not digitally signed.

Nothing has to be installed, and no internet connection is needed.

## Share it

`Application.exe` is one complete file. Copy it to a USB stick or send it as a **document** in WhatsApp. Some e-mail services refuse `.exe` files; put the file in a `.zip` first.

## Pages

| Page | Use |
|---|---|
| Start | One card for each device: last session, **Start**, **Demo** |
| Live | Signal, 3D hand, closure, pressure, plots and E-STOP |
| Actuators | Travel, goal, force and voltage of every motor |
| Boards | Connected board, program installation, calibration, messages |
| Runs | Finished runs in one table and one plot |
| Results | Result figures of the project |
| About | Project, author, supervisor and version |

## Keys

| Key | Action |
|---|---|
| F5 / F6 | Start / pause |
| F7 | Demo |
| F11 | Presentation mode |
| Esc | E-STOP |
| Ctrl+P | PDF report |

## Exports

A run is saved as PDF, Excel, CSV or image, with the logos, the names, the settings and the results. The program writes them to `Documents\EEG_Hand_System\exports`. Examples are in [`Application/Example_Outputs`](../Application/Example_Outputs).

## Start from the source

```bash
pip install -r 08_GUI/software/requirements.txt
python 08_GUI/start_application.py
```

## Build `Application.exe` again

This is needed only after a change in `08_GUI`. The steps are in [`08_GUI/build/README_BUILD.txt`](../08_GUI/build/README_BUILD.txt). Check the new file with `Application.exe --self-test OUTPUT_FOLDER`: it operates every page and writes `result.txt`.

## Folder `08_GUI`

| Item | Content |
|---|---|
| `start_application.py` | Program with all pages |
| `software/eegbio` | Signals, classifier, supervisor, controller, simulation, boards, exports |
| `software/firmware` | Ready programs that the application installs on the boards |
| `software/models`, `software/models3d` | Trained classifier and 3D hands |
| `cad_frames` | Pictures of both devices for the reports, one folder per case |
| `icons`, `build`, `tests` | Icons, build script, 59 unit tests |
