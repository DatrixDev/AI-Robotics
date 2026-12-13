# AI Robotics

**AI-Powered Mobile Robot for Autonomous Object Detection, Grasping and Sorting**

This repository develops the project incrementally. The first working system will detect and sort five custom object classes while the mobile base is stationary. Navigation, voice control and XiaoZhi AI are later extensions.

## Current status

Phase 0 is accepted. Lesson 1A (pixels/image matrix) was run successfully by the user. Lesson 1B (webcam/HSV masks) is in progress. No AI pipeline or robot manipulation behavior is marked complete. See [docs/PROGRESS.md](docs/PROGRESS.md) and the detailed [teacher-material review](docs/TEACHER_MATERIALS.md).

## Hardware facts currently supplied

- Raspberry Pi 4, Arduino Nano ATmega328P, Logitech C270 USB camera, PCA9685 at `0x40`, PS2 controller, differential-drive base, arm and gripper.
- Existing firmware: [firmware/original_ps2.ino](firmware/original_ps2.ino); it uses 9600 baud and `speed_run_smooth`.
- PS2: DAT D12, CMD D7, SEL D10, CLK D13. Motors: right DIR/PWM D2/D6 and left D4/D5. Auxiliary motor IN3 D8, IN4 A0, ENB D3. PCA9685 channels 12–14 at 50 Hz.
- MG996R position servos are the planned replacement for continuous-rotation servos; installation and calibration remain unverified.
- The available RGB camera is monocular. Later planar localization will prioritize calibration and homography; movable bins are planned to use ArUco IDs. No depth camera is required.
- An RTX 4050 Laptop GPU with 6 GB VRAM is available for later training; training settings will be measured rather than copied from Colab examples.

## Object classes

| ID | Name | Default bin |
|---:|---|---|
| 0 | cube | bin_1 |
| 1 | bottle | bin_2 |
| 2 | box | bin_3 |
| 3 | can | bin_4 |
| 4 | ball | bin_5 |

Object color and shape are attributes, not additional classes. Sorting rules and bin locations will be configurable. Target selection and destination selection are independent.

## Project layout

```text
references/       Teacher source files; read-only
firmware/         Original Arduino sketch
configs/          Camera and HSV threshold settings
scripts/          Small Phase 1 practice programs
outputs/          Generated lesson images (ignored by Git)
docs/             Scope, architecture, hardware, learning plan, materials and progress
```

Only add implementation folders when a phase needs them. Keep original course materials out of public Git repositories.

## Windows lesson environment

The MSYS2 Python is left untouched. The project `.venv` uses the python.org CPython 3.14.10 interpreter and only has the current Phase 1 image-processing dependencies (NumPy and OpenCV). To activate in PowerShell:

```powershell
\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation scripts, run commands directly with `.\.venv\Scripts\python.exe`. See [the first lesson](docs/LESSON_01_PIXELS.md) for the demo command and explanation. PyTorch/CUDA and Ultralytics are intentionally deferred until their lesson/training phase.

## Learning route

1. Phase 0: inspect course materials, firmware, environment and architecture (accepted).
2. Phase 1: camera, image matrix, BGR/HSV, masks, contours and colored blocks (in progress).
3. Phases 2–4: detection fundamentals, CNN/YOLO inference and carefully evaluated custom training.
4. Phases 5–8: calibrated localization, measured arm kinematics, grasping and configurable sorting.
5. Phases 9–11: Pi deployment/benchmark, mobile navigation and voice/LLM extensions...

Read `docs/LEARNING_ROADMAP.md` for sequence and `docs/HARDWARE.md` before any hardware-related change. Phase 1 is in progress; see `docs/PROGRESS.md` for verified results and pending student exercises.

## Phase 4C - Dataset Preparation

Run `.venv/Scripts/python.exe scripts/prepare_dataset.py`; tests: `scripts/test_prepare_dataset.py`. See [audit report](docs/PHASE_4C_DATASET_PREPARATION.md). Export is blocked: missing ball data, only two independent groups, and unresolved annotation warnings.

Phase 4C update: four-class export now available via `scripts/prepare_four_class_dataset.py`; source five-class mapping preserved. See Phase 4C report for latest paths, split counts and evaluation limitations. Earlier five-class export blockers are historical.

## Phase 5 — camera YOLOv10

Chạy `.venv-yolo/Scripts/python.exe scripts/03b_yolo_camera.py`. Model local mặc định `models/sorting_objects.pt`; A bật/tắt AI, thanh confidence mặc định 0.3. Xem [hướng dẫn và kiểm thử](docs/PHASE_5_REALTIME_DETECTION.md).
