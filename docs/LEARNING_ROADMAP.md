# Learning Roadmap

Each session is taught in Vietnamese and follows: goal, prerequisite concepts, teacher page/cells, explanation and formulas, simple example, annotated code, PowerShell commands, expected result, exercises, robot connection and completion criteria. Aim for about 30% theory and 70% practice. Do not advance before the current exercise is tested.

| Phase | Study and build | Evidence before moving on |
|---|---|---|
| 0 Setup and reading | Review all 12 course files, existing firmware, environment and target architecture. | Source inventory, course map, hardware unknowns and baseline environment recorded. |
| 1 Computer vision | Pixels, matrices, RGB/BGR, HSV, threshold masks, morphology, contours, boxes, centroids and camera capture. OpenCV HSV/camera details are supplemental to course detection materials. Start with the still-image/pixel lesson, then camera, then masks and geometric features. | Logitech C270 detects multiple red, green, blue and yellow blocks in one scene; record lighting limitations. |
| 2 Detection foundations | Classification/localization/detection/segmentation, boxes, confidence, sliding windows, naive detection, IoU and NMS. Use Naive notebook/slides and NMS notebook plus TA slides. | Explain and run baseline/IoU/class-aware NMS on examples. |
| 3 CNN and YOLO | Convolution, kernel, feature map, padding/stride/pooling, ResNet, backbone/neck/head, loss and propagation. Use Wednesday/Friday and YOLO slides. | Understand inference outputs; run course YOLOv10 pretrained inference on image/video/webcam. |
| 4 Dataset and fine-tuning | Five-class capture/labels, EDA, split integrity, augmentation, transfer learning, evaluation and unseen instances. Use Helmet Safety solution. | Reproducible training/evaluation report with per-class metrics and held-out objects. |
| 5 Localization | Intrinsics/extrinsics/distortion, pinhole model, planar homography, world transforms and monocular depth limits. Supplemental. | Measure a planar test grid and validate pixel-to-world errors using a ruler. |
| 6 Arm control | Inspect servos, DOF, links, limits, neutral pose, calibration, FK/IK, workspace and gripper. Supplemental; measure first. | Safe bounded bench tests and verified reachable poses, with MG996R installation actually tested. |
| 7 Autonomous grasp | Detection → target → localization → feasibility → grasp → IK → Arduino; begin with stopped base and light objects. | Repeated successful/failed picks recorded, collision and timeout paths checked. |
| 8 Sorting | Five bins, coordinates/state, configurable rule mapping, keyboard target/bin choice and result verification. | Demonstrate default and user-selected destinations independently of target class. |
| 9 Pi deployment | ARM64 environment, compatible dependencies, serial connection, inference benchmark and whole pipeline. | Measured FPS/latency/CPU/RAM and end-to-end test; no unmeasured real-time claim. |
| 10 Mobile operation | Visual servoing and obstacle/search behavior; no wheel-distance claims without encoders. | Measured approach/alignment success with safety stop. |
| 11 Voice/LLM | Vietnamese command parsing, structured task and validation layer. No raw LLM motor commands. | Invalid, ambiguous, unreachable and valid requests all produce safe outcomes. |

## Confirmed project constraints

- Use the available Logitech C270 as a single RGB camera; do not require a depth camera. Later prefer calibration and planar homography for a fixed work plane, and explain monocular depth limits.
- Bins can move during demos. Add ArUco marker IDs and detect their poses in a later phase so destination positions can be refreshed; calibrate marker-to-workspace geometry before treating poses as metric.
- Keep the five custom classes and IDs fixed: `0 cube`, `1 bottle`, `2 box`, `3 can`, `4 ball`.
- Use the RTX 4050 Laptop GPU (6 GB VRAM) for later training when appropriate. Choose batch/image size from measured memory use; do not copy Colab's batch size 256.

## Recommended study emphasis

Study carefully: box coordinate conventions, IoU, greedy NMS, class mapping, data leakage, precision/recall/mAP, image-to-world calibration and joint limits. Study later: detailed historical architecture variants, DETR survey, SLAM, ROS2/Nav2 and voice/LLM integration.
