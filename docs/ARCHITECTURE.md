# System Architecture

## Responsibility split

**Raspberry Pi 4:** camera capture, preprocessing, YOLO detection, color/shape attributes, object localization, target selection, grasp planning, kinematics after measurements, sorting rules, state machine, safety checks and serial client.

The initial camera is monocular RGB (Logitech C270); do not assume metric depth from a single RGB frame. Later localization should use camera calibration and a validated planar homography for a fixed work surface, with its limits recorded. Repositionable bins will be identified by ArUco marker IDs, with marker pose mapped into the robot/workspace frame after calibration. Neither feature is implemented in Phase 1.

**Arduino Nano:** preserve working motor behavior, PS2 manual operation, PCA9685 interface, bounded actuator commands, serial parsing, watchdog and hardware-safe fault handling. AUTO and MANUAL must be independent; a disconnected PS2 must not prevent AUTO.

## Planned data flow

```text
Camera → Detection → Attributes → Target selection → Calibrated localization
       → Feasibility/safety → Grasp plan → Validated serial command → Arduino
       → Placement → Result check → Recovery or next target
```

Destination selection receives the selected target and configurable rules independently. Bin choice is not embedded in a YOLO class mapping.

## Development boundaries

- Use small modules for vision, localization, manipulation, sorting, hardware and control when those phases begin.
- Keep study notebooks separate from product code. Use a mock hardware controller on Windows and in tests.
- Put camera/device values, safety limits, bin poses and default rules in configuration rather than source constants.
- Keep the five object classes fixed (`cube`, `bottle`, `box`, `can`, `ball`). ArUco bin IDs identify destinations and do not add object classes.
- Future serial protocol needs framing, validation, bounded values, timeout and watchdog. It must be designed from the existing sketch and measured hardware, not assumed here.
- The listed architecture is a destination; create only files needed for the active phase.

## Decisions still open

Arm geometry/DOF, servo-to-joint mapping and calibration; motor-driver model and sign convention; auxiliary motor function; camera mounting/field of view; Pi OS and available serial port; exact actuator safe state while carrying a load.

## Phase 5 implemented perception boundary

Existing OpenCV camera viewer -> one pending frame -> inference worker -> immutable DetectionFrame plus its original frame -> main-thread rendering. Pixel results only, no robot commands. Model IDs mapped by checkpoint names to preserved five-class system IDs. See PHASE_5_REALTIME_DETECTION.md.
