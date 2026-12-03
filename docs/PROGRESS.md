# Project Progress

## Current phase

**Phase 2 - Object Detection Fundamentals, Lesson 2A: Detection task outputs.** Phase 1 is complete. User confirms Lesson 1C GUI/masks/trackbars worked and morphology improved noise. Lesson 2A is implemented; student visual run and explanation are pending.

## Completed in this session

- Workspace inventory: 12 requested teacher source files were found under `references/`; `firmware/original_ps2.ino` was found and read. There was no Git repository metadata at the workspace root during inspection.
- Read all 4 notebooks cell by cell: 112 cells total (80 code, 32 Markdown); no notebook cell was executed.
- Read all 8 PDFs: 567 pages total. Text and figures were reviewed; PDF page render sheets were visually inspected. No original course file was edited.
- Reviewed the Arduino pin map, setup, PS2 failure paths, servo pulses, auxiliary motor handling and `speed_run_smooth`.
- Phase 0 hardware baseline: Windows 11 Home 64-bit; Intel i7-14650HX (16 cores/24 threads), 16 GiB RAM, Intel UHD and NVIDIA RTX 4050 Laptop GPU with 6141 MiB reported. The shell's `python` is MSYS2 UCRT64 Python 3.14.5 without pip; it remains unchanged. Python launcher `py` is unavailable.
- Created initial documentation; implementation tree is intentionally not scaffolded with empty files.

## Teacher material findings

The detailed document-to-page/cell map and exercise proposal are in `docs/TEACHER_MATERIALS.md`. Main sequence: naive sliding-window detection → box overlap/IoU/NMS → detection/CNN architecture → YOLO → pretrained inference → custom dataset fine-tuning. The Naive notebook has an incorrect distance expression; the NMS notebook parser assumes CRLF and its NMS ignores class labels. TA mAP text calls 0.50–0.95 at 0.05 increments nine thresholds, but inclusive endpoints produce ten.

## Files created

- `AGENTS.md`
- `README.md`
- `docs/PROJECT_SCOPE.md`
- `docs/ARCHITECTURE.md`
- `docs/LEARNING_ROADMAP.md`
- `docs/HARDWARE.md`
- `docs/CAMERA_FIELD_OF_VIEW.md`
- `docs/TEACHER_MATERIALS.md`
- `docs/LESSON_01_PIXELS.md`
- `docs/LESSON_01B_CAMERA_HSV.md`
- `docs/LESSON_01C_MORPHOLOGY_TRACKBARS.md`
- `docs/LESSON_02A_DETECTION_TASKS.md`
- `requirements.txt`
- `scripts/lesson01_pixels.py`
- `scripts/detect_color_blocks.py`
- `scripts/lesson02_detection_tasks.py`
- `configs/camera.yaml`
- `configs/color_thresholds.yaml`
- `docs/PROGRESS.md`

## Files modified

- `README.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/HARDWARE.md`, `docs/LEARNING_ROADMAP.md`, `docs/TEACHER_MATERIALS.md`, `docs/PROGRESS.md`, `requirements.txt`
- Original firmware and teacher materials remain unmodified.

## Tests and physical results

### Phase 0

- Teacher material and firmware review was completed as documented above; source files were not edited.
- No AI pipeline, servo installation, grasping or sorting was tested.

### Phase 1, Lesson 1A implementation check

- Verified official python.org Windows releases and PyTorch's supported Windows Python range. Installed signed CPython 3.14.10 per-user without changing PATH/MSYS2; created project `.venv` from it. The environment is deliberately independent of the active MSYS2 Python 3.14.5.
- Installed NumPy 2.5.5 and OpenCV 4.14.0 in `.venv` from `requirements.txt`; no Torch, CUDA package or Ultralytics installed yet.
- Ran `scripts/lesson01_pixels.py --demo --pixel-x 80 --pixel-y 80 --headless`; verified shape `(240,320,3)`, `uint8`, BGR `(0,0,255)`, RGB `(255,0,0)`, saved copy, and unchanged non-selected pixel.
- At the time of the initial Lesson 1A setup, only the built-in camera was listed. The user later confirmed C270 was plugged in; the updated enumeration and stream result are recorded under Lesson 1B below.
- Re-ran the image file input/read/write path under CPython 3.14.10/OpenCV 4.14.0; output dimensions and edited pixel were verified.
- GUI `cv2.imshow` path and the student's own PowerShell run are still pending.

### Phase 1, Lesson 1A student verification

- User reports successfully running the lesson and seeing both `Original image` and `Edited copy` windows.
- Lesson 1A completion is recorded from the user's actual run.

### Phase 1, Lesson 1B implementation check

- Added YAML-configured camera selection and HSV ranges. Camera index remains explicit; device index is not assumed from its Windows friendly name.
- Added a live capture loop with `q`/Esc exit and `finally` release; no motor/servo controls are imported or called.
- Synthetic 640×480 patch image produced exactly two detected regions for each configured color (red, yellow, green, blue).
- Processed three real frames from the integrated camera at index 0 during initial checks; threshold regions were present but this was not a controlled color test.
- PyYAML 6.0.4 was added for lesson YAML settings. Torch/CUDA/Ultralytics remain uninstalled.
- Ran the live GUI path on the configured C270 for 60 frames; the program exited normally and released the camera. The user has not yet confirmed the visual preview or tested with four intentionally placed color blocks.
- After the user confirmed C270 was plugged in, Windows enumeration found `Logi C270 HD WebCam` (`USB VID_046D&PID_0825`). OpenCV index 0 is the integrated camera and index 1 is C270. C270 returned black frames at 640×480; requesting 1280×720 through DirectShow produced a nonuniform frame. Updated `configs/camera.yaml` to index 1 and 1280×720. After up to 10 black startup frames are skipped, the default pipeline processes three 720p frames and releases the camera; one run yielded red 1 and blue 3, with no green/yellow. Counts vary with the uncontrolled view; this is not a four-object accuracy test.

### Phase 1, Lesson 1B student verification

- User confirms the C270 view, boxes, centroids and four masks worked. Skin produced false red regions and other noisy blobs; HSV thresholding has no object semantics.

### Phase 1, Lesson 1C implementation

- Added configurable Opening then Closing, raw/clean masks, contour area limits, circularity and aspect-ratio filters in `scripts/detect_color_blocks.py`.
- Added live color selection and HSV trackbars; red hue wrap remains supported. GUI shows original frame, filtered annotations, raw masks and cleaned masks side by side.
- Added `docs/LESSON_01C_MORPHOLOGY_TRACKBARS.md`. Morphology, trackbars and contour geometry are **KI?N TH?C B? SUNG**, absent from the teacher files.
- `py_compile` and synthetic demo passed. Deterministic noise test reduced red mask pixels 29,296 to 29,194 while retaining two red contours and two regions per color. Circularity 0.95 rejected all demo objects, illustrating heuristic limits.
- User confirms the C270 GUI showed all required masks/trackbars and morphology improved mask noise. Phase 1 Lesson 1C is complete based on this user-run verification.

### Camera field-of-view investigation

- User reported a narrow/zoomed C270 view and left/right mirror. DirectShow produces 1280x720 frames. Tested 640x480, 800x600 and 320x240; keep the requested 1280x720. FOURCC is YUY2. Media Foundation had stream-selection warnings/errors on changing capture modes.
- `CAP_PROP_ZOOM` currently accepts configured value 0 and reports 0; it also accepted test values 1, 2, 5, 10 and 100. Camera config requests 0. Added `flip_horizontal: true` and apply `cv2.flip(frame, 1)` before segmentation to correct the mirror reported by the user. The recognition algorithm is unchanged.
- Added startup logging for requested/reported resolution and an optional `--camera-settings` DirectShow property page.
- Logitech's current product/spec pages describe the C270 as fixed-focus, with published diagonal FOV values of 55/60 degrees and widescreen capture up to 720p; details are in `docs/CAMERA_FIELD_OF_VIEW.md`.
- `py_compile`, synthetic color demo and finite C270 capture pass. Startup logs confirm requested/reported 1280x720 and current zoom 0. Asymmetric synthetic marker maps x=3 to x=16 after horizontal flip. The user confirms Lesson 1C GUI/morphology behavior. The user should confirm camera orientation visually on next run.

### Phase 2, Lesson 2A implementation check

- Read source notebook cells 7, 9-14 (ResNet18 classification/preprocessing), cells 16-17 (image shape and sliding-window crop), and slide `[slide]-Naive-Object-Detection.pdf` pp. 3-10 (classification/localization/detection/segmentation distinctions).
- Added a visualizer showing the same synthetic scene as image classification, one-object localization, multi-object detection, and segmentation masks. Illustrative detection scores are labeled as examples, not model output.
- `py_compile` passed. `--headless` generated a 1280x800 PNG; its four panels were visually inspected. The student GUI run and concept exercise are pending, so Lesson 2A is not complete and no later lesson should start yet.

## Decisions

- Preserve the five custom IDs and names. Treat color/shape as attributes.
- Keep target and destination selection independent, with bins and rules configurable.
- Keep the mobile base stationary until grasp and sorting work.
- Preserve working firmware behavior and pins; resolve physical uncertainties before actuator redesign.
- Use official per-user CPython 3.14.10 plus project `.venv`, separate from MSYS2. Current Phase 1 dependencies are NumPy/OpenCV/PyYAML; PyTorch/CUDA/YOLO will be installed when needed and after rechecking compatibility.
- The C270 is the planned monocular RGB camera. Later localization prioritizes calibration and planar homography; ArUco bin markers will refresh moveable bin poses. RTX 4050 Laptop 6 GB VRAM is reserved for later training; tune batch size experimentally.
- YOLOv10's course pretrained model is not presumed to recognize all five custom classes. Current official model docs describe its end-to-end NMS-free inference head; teach course NMS separately and verify exact library API/version before implementation.

## Unresolved issues

- Need hands-on measurements/inspection for arm joints, link lengths, DOF, servo mapping and limits; driver/motor details; auxiliary mechanism; power budget; camera pose; Pi OS and serial device.
- `speed_run_smooth` takes one step of 15 per invocation with no elapsed-time normalization; preserve its observed behavior pending controlled review, and assess separately before asynchronous protocol integration.
- The current firmware returns from the loop on PS2 configuration failure and does not expose AUTO; a future derived controller must avoid coupling AUTO availability to PS2.
- Color thresholds have only been validated on synthetic patches and one uncontrolled live view; tune using known colored blocks and varied lighting before using them for robot sorting.
- Camera flip is configured from the user's report; confirm the left/right direction visually on the next run. Future calibration must use the same orientation transform.

## Next action

Run the visualizer:

```powershell
.\.venv\Scripts\python.exe scripts\lesson02_detection_tasks.py
```

Explain the four output types, read the bottle box `(270,95,365,315)`, and tell why the ResNet18 softmax score in teacher notebook cell 13 is a class score for an image/patch rather than box-coordinate accuracy. Do not begin ResNet implementation or sliding windows until this is tested. Lesson notes: [`LESSON_02A_DETECTION_TASKS.md`](LESSON_02A_DETECTION_TASKS.md).
