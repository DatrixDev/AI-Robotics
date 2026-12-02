# Project Scope

## Goal

Build an AI-powered mobile robot that detects several objects, derives useful visual attributes, localizes a selected object, plans a feasible grasp, places it in a selected bin, checks the result and recovers safely from failure.

## Official object labels

| ID | Dataset label | Default bin |
|---:|---|---|
| 0 | cube | bin_1 |
| 1 | bottle | bin_2 |
| 2 | box | bin_3 |
| 3 | can | bin_4 |
| 4 | ball | bin_5 |

Classes represent object families, not individual instances. YOLO predicts object class and image-space location. OpenCV may derive color and geometric shape attributes. Custom IDs must not be confused with COCO IDs.

## Staged scope

- First keep the base stationary and establish camera vision, detection, calibration, arm feasibility, grasping and sorting.
- Check opening, payload, reach, collision and object suitability before every grasp.
- Configure bins with independent IDs, colors, coordinates and state. Keep target selection separate from destination selection; store default rules in configuration.
- Add navigation/visual servoing only after reliable pick-and-place. Add speech/LLM last, with structured commands validated by the same safety layer.

## Excluded from initial phases

No SLAM, ROS2/Nav2, LiDAR, depth camera, encoders or voice interface is required to start. No assumption is made that a camera box is a metric coordinate or that three servos imply a three-axis positioning arm.

## Completion evidence

Mark a capability complete only after an appropriate reproducible software test or safe, documented physical trial. Report whether evidence is simulation/mock, webcam, or physical hardware.
