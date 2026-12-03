# Hardware Inventory and Unknowns

## Supplied facts

- Raspberry Pi 4; Arduino Nano ATmega328P; Logitech C270 USB RGB camera; PCA9685 at I2C address `0x40` and 50 Hz.
- Differential-drive robot with right motor direction/PWM D2/D6 and left D4/D5.
- PS2 wiring: DAT D12, CMD D7, SEL D10, CLK D13.
- Auxiliary driver signals: IN3 D8, IN4 A0, ENB D3. What it drives is not yet identified.
- PCA9685 channels 12, 13 and 14; original sketch uses continuous-rotation pulse values and serial 9600 baud.
- Existing `speed_run_smooth` is present in original sketch and should be preserved when adapting tested behavior.
- Three continuous-rotation servos are planned to be replaced by MG996R positional servos; installation/calibration have not been verified.
- No wheel encoders. No request for depth camera, LiDAR, multiplexer or encoder purchase in initial work.
- User confirms the available camera is a Logitech C270 RGB monocular USB camera; no depth camera purchase is planned. Initial object localization should assume a fixed camera and a measured planar work surface, then use calibration/homography where valid.
- The five sorting bins may move between demonstrations. Each bin must later have an ArUco marker/ID so its pose can be re-detected; this is a planned feature, not yet implemented or physically tested.
- Training hardware available for a later phase: NVIDIA RTX 4050 Laptop GPU, 6 GB VRAM. Training parameters must be selected empirically for that memory budget.
- Windows lists both `Integrated Camera` and `Logi C270 HD WebCam` (`USB VID_046D&PID_0825`). OpenCV DirectShow index 0 is the integrated camera. Index 1 is the C270: at requested 640×480 it returned black frames, but at 1280×720 it returned a nonuniform 720p frame. The project camera config now uses C270 index 1 at 1280×720; color performance on intentional objects remains to be checked.
- Camera view: DirectShow returns 1280×720 frames. `CAP_PROP_ZOOM` now accepts configured value 0 and the capture is left there. User reports left/right mirroring; `flip_horizontal: true` corrects frames before vision. Keep this orientation consistent during later camera calibration. Details: [`CAMERA_FIELD_OF_VIEW.md`](CAMERA_FIELD_OF_VIEW.md).

## Unknowns to resolve by inspection/measurement

- Motor driver make/model, wiring polarity and current limits.
- Auxiliary motor/mechanism purpose and safe stop behavior.
- Each arm joint's mechanical function, number of independent DOF, link lengths, axis directions, servo channel mapping and mechanical limits.
- MG996R supply, stall/current budget, horn/link fit, safe endpoints and calibration offsets.
- Gripper opening, force, payload, object mass/size envelope, arm reach and load-holding safe state.
- Camera mounting pose, lens/focus, image resolution/frame rate and work-plane relation.
- Raspberry Pi OS/architecture, Arduino USB serial device, power supply ratings and common-ground arrangement.

## Safety baseline

Do not power three servos from the Nano 5 V pin. Do not run physical actuation in software tests. Validate commands and joint/speed limits in software. Define watchdog behavior and a load-aware arm fault state before enabling AUTO. Treat command angle as a requested position, not measured feedback.

## Original firmware observations

`firmware/original_ps2.ino` initializes motor pins, PCA9685 and PS2, sets 50 Hz and 9600 baud, and contains `speed_run_smooth`. If PS2 configuration fails, `loop()` returns immediately, preventing AUTO code in that sketch. If PS2 reads fail, it ramps wheel targets to zero but does not explicitly stop the auxiliary motor or servo outputs. Current servo logic emits continuous-rotation pulse commands; these are not positional-angle commands for MG996R. These findings are review notes, not edits to the original sketch.
