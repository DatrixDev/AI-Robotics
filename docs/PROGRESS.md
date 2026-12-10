# Project Progress

## Current phase

**Phase 4 — Custom Dataset and Fine-tuning, Phase 4A: image collection.** User confirms Phase 3A pretrained YOLOv10n and Phase 3B Windows Logitech C270 inference ran successfully. Phase 4A collector is prepared; camera selection/capture has not yet been run in this session.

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

Run the Phase 4A collector from `.venv-yolo`, visually select the Logitech C270, and confirm the live preview. Use 0–4 to choose a class, I to assign physical object IDs, X for a manual image, A for 2-second interval capture, and N when starting a new physical sample. Also capture multi-object and background scenes (M/B). Verify saved images, metadata, class counts and near-duplicate filtering before collecting the full dataset.

### Phase 2, Lesson 2B student verification

- User reports successfully running all nine cells on Google Colab with GPU Tesla T4, using a water-bottle image.
- Observed many overlapping sliding-window boxes that cover portions of the bottle. This matches the method: fixed 224×224 crops are classified independently with stride 30; the classifier predicts a crop class but does not regress the object's full boundaries. This confirms inference ran, not full-object localization.

### Phase 2, Lessons 2C and 2D prepared

- Added Colab notebooks for IoU and greedy hard NMS. Both rerun actual pretrained ResNet18 inference on uploaded images and use actual sliding-window candidates rather than fabricated predictions.
- Lesson 2C references the Naive Object Detection notebook cells 41–48, Naive slide pp. 11–25, and TA_Object_Detection pp. 12–16. User confirms interactive ground-truth annotation worked and reports maximum IoU 0.102 against the whole bottle.
- Lesson 2D references nms_pytorch.ipynb cells 2–4, Naive notebook cells 41–48, and TA pp. 12–16. User confirms NMS ran and displayed before/after outputs; sliding-window detections still did not localize the full bottle.
- Colab remains the execution environment for Phase 2–4 deep-learning exercises; Windows remains the primary project development environment, and Raspberry Pi 4 is the final product deployment target.


### Phase 2, Lesson 2C — interactive ground-truth annotation

- Updated `notebooks/02c_iou_sliding_window.ipynb` to replace manual `gt_box` coordinate entry with an in-notebook Colab canvas. The learner draws the full-object box with the pointer; canvas coordinates are scaled to original-image pixels and rounded outward, then the Confirm button calls a Colab kernel callback to set `gt_box`. Redraw clears the selection and allows a replacement.
- ResNet18 inference, 224×224 sliding-window candidates, and the IoU equation remain unchanged. The interface is explicitly labeled `KIẾN THỨC BỔ SUNG` and is only an annotation input utility, not a detection algorithm.
- User later confirmed the Colab ground-truth drawing widget worked and reported maximum IoU 0.102 against the full bottle.


## Phase 2 completion — user-reported experiments

- User confirms completing Lessons 2A, 2B, 2C and 2D in Google Colab.
- 2B: actual pretrained ResNet18 on Tesla T4 and a water-bottle image; many overlapping fixed-window boxes covered only parts of the bottle.
- 2C: interactive ground-truth annotation worked; maximum IoU against the whole bottle was 0.102.
- 2D: NMS executed and showed before/after results, but did not make the sliding-window system localize the entire bottle. NMS removes redundant candidates; it does not merge or regress box boundaries.
- Limitation: this baseline uses an ImageNet classifier on fixed 224×224 crops with stride 30. It has no learned object-boundary regression, so it is inefficient and not an appropriate grasp-localization output. No further time will be spent optimizing it.

## Phase 3 preparation — YOLOv10

- User's current plan prioritizes Colab for Phase 2–4 DL; Windows remains primary product-development environment, Raspberry Pi 4 remains final deployment platform.
- Added `notebooks/03a_yolov10_pretrained.ipynb` following the teacher pretrained-inference lesson. It checks Colab CUDA, loads `yolov10n.pt`, uploads the Phase 2 bottle and a separate multi-object image, reports model class/confidence/xyxy and plots annotations; it includes a comparison with the user-reported Sliding Window result.
- Added `scripts/03b_yolo_camera.py` for perception-only live C270 inference on Windows, using `configs/camera.yaml`, reported camera resolution, configured horizontal flip, display/quit path, FPS estimate and periodic class/confidence/xyxy logging. It does not use Arduino, serial, motors or servos.
- Teacher mapping used: `[Solution]_YOLOv10_Pre-trained_Inference.ipynb` cells 1–15, `slide.pdf` pp. 16–57 and 74–92, project description pp. 1–15. Reduced CNN context is drawn from Wednesday slides pp. 53–87 and YOLO historical representation from `Object Detection_4_v2.pdf` pp. 13–72. See `docs/TEACHER_MATERIALS.md`.
- Session access note: re-read tracked `AGENTS.md`, `PROGRESS.md`, `LEARNING_ROADMAP.md`, and `TEACHER_MATERIALS.md` via the connected repository. `references/` is intentionally absent from the tracked Git tree, and the local shell runner was unavailable; therefore the original files could not be opened again in this session. Their Phase 0 page/cell map is used without claiming a fresh reread.
- Environment compatibility: prior project inventory recorded CPython 3.14.10 in `.venv` and no local torch/torchvision installation at that point. Official PyTorch Windows guidance currently lists Python 3.10–3.14. No packages were installed or existing environment modified in this session; deep-learning inference is directed to Colab.
- User verification supersedes the earlier pending status: user confirms YOLOv10n pretrained inference in Colab and YOLOv10n C270 detection in Windows. No benchmark/FPS or robot grasp verification was supplied.


## Phase 3 completion — user-reported results

- User confirms 3A and 3B completed: YOLOv10n pretrained inference and Logitech C270 detection ran successfully on Windows.
- Windows inference environment reported by user: Python 3.12.10 in `.venv-yolo`, PyTorch 2.11.0+cu128, CUDA available, RTX 4050 Laptop 6 GB, Ultralytics 8.4.226.
- Actual camera index must be confirmed on each setup/run; do not assume index 1. The user did not report FPS or grasping tests.

## Phase 4A — dataset collector prepared

- Read tracked `AGENTS.md`, `PROGRESS.md`, `LEARNING_ROADMAP.md`, `TEACHER_MATERIALS.md`, camera configuration, `.gitignore` and requirements. Relevant teacher map: `slide.pdf` pp. 16–57 and 74–92; project description pp. 15–19; YOLOv10 fine-tuning solution cells 1–14 and 16–24; TA EDA pp. 3–8.
- `references/` course source files are intentionally ignored/not present in the GitHub tree; this session reviewed the existing page/cell map, and does not claim to have freshly opened those original files.
- Added `scripts/camera_selection.py`: scan available OpenCV indexes and require the user to identify C270 from a live preview; no camera index is assumed.
- Added `scripts/collect_dataset.py`: keyboard class selection, single/multi-object/background mode, manual and interval capture, object/session IDs, class/image counts and average-hash near-duplicate rejection. Raw images carry `raw_unannotated` metadata; this collector does not produce YOLO box labels and never actuates hardware.
- Added `docs/PHASE_4A_DATA_COLLECTION.md` with the collection workflow, hotkeys, metadata/split rationale and Phase 4B–4D plan.
- Updated collector controls to match the user's proposed capture workflow: X manual capture, A auto every 2 s by default, N new physical-object capture group, 0–4 classes, plus M multi-object, B background and I physical IDs. Class switching no longer silently changes the object group. Capture group ID is written to each metadata record.
- Set camera config index to null so inference/collection requires live selection or explicit override. Updated the prior YOLO camera script to use the chooser when no explicit index exists.
- Added `.venv-yolo/`, `runs/` and `wandb/` to `.gitignore`; existing dataset and `.pt` ignores remain.
- User reports Python 3.12.10, PyTorch 2.11.0+cu128, CUDA and Ultralytics 8.4.226 in `.venv-yolo`. Collector uses OpenCV, NumPy and PyYAML only; no package installation or environment changes were performed.
- Code reviewed statically only. Camera chooser, capture, duplicate filtering and metadata have NOT been physically tested. User must run Phase 4A and report results before it is marked complete.
- Initial collection target documented from the user's plan: about 15 physical objects (3 samples/class) and about 50 useful images/object, around 750 pre-filter images; this is a starting target, not a mandatory minimum. Bottle and can should be empty; select objects within verified gripper/workspace limits.

## 2026-12-08 Phase 4B
- Kiểm tra 754 metadata và ảnh tồn tại: 538 single, 107 multi, 109 background. Người dùng xác nhận thu ảnh; ball còn thiếu.
- Thêm auto_label.py và review_labels.py, YOLO output, resume, background rỗng, cảnh báo thiếu số lượng/low confidence và review toàn ảnh.
- Đã pass py_compile, assertion chuyển YOLO và background rỗng. Môi trường kiểm tra Python 3.12.10, torch 2.11.0+cu128, CUDA=True, transformers chưa có.
- Chưa chạy inference, download weights, tương tác GUI hoặc xác minh chất lượng nhãn. Hướng dẫn dùng môi trường riêng, chưa cài package.
- Đọc lại notebook Helmet Safety Finetuning cells 1–24. Grounding DINO/GUI là KIẾN THỨC BỔ SUNG. Tiếp theo kiểm thử model/GUI, review và thêm ball; chưa split/train.

## 2026-12-08 Cải tiến reviewer Phase 4B
- Thêm chọn box nhỏ nhất, Tab/listbox, confidence, Delete/Ctrl+S/mũi tên, bộ đếm, gợi ý class-aware NMS/containment không xóa tự động.
- Thêm B1-Motion preview xanh lá nét đứt, kéo đa hướng, handle cạnh/góc resize, move, Ctrl+Z, Esc; Add class không đổi box cũ.
- Navigation/close hỏi khi chưa lưu; chỉnh nhãn đã reviewed cần xác nhận; JSON thay đổi ngoài chương trình bị chặn lưu.
- Kiểm tra thực tế thấy 754 ảnh và 754 annotation JSON, 11 reviewed (người dùng nêu 10). Không ghi dữ liệu, không chạy Grounding DINO.
- PASS py_compile, kiểm thử logic selection/class-aware containment/reverse drag/bounded move/Add class/undo; hash toàn bộ dataset trước-sau kiểm thử giữ nguyên. Tkinter smoke test khởi tạo/render/cycle/cancel/bindings chạy riêng; chưa kiểm thử toàn bộ thao tác bằng tay trên màn hình.

## 2026-12-11 Phase 4C

- Verified backup of 2269 files by SHA-256 and ZIP checks; source unchanged.
- Audit: 754 images, 136 reviewed, 618 unreviewed, 109 empty backgrounds, 1371 boxes; ball=0. No unreviewed images excluded.
- Two object images have empty labels; 39 expected-count warnings and 11 possible duplicate pairs. No missing labels, invalid classes, out-of-bounds boxes or exact duplicate boxes.
- Only two independent session/object components (645 and 109 images); three-way 70/20/10 export blocked. No training.
- Five unittest cases passed on CPython 3.14.10; export tested on fixtures only. Colab and image decoding not verified.
- Next: manually inspect listed warnings and collect ball plus independent physical objects/sessions. See PHASE_4C_DATASET_PREPARATION.md.
