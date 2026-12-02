# Project instructions for AI-Robotics

## Learning and source materials

- Guide the student in Vietnamese, with roughly 30% theory and 70% practice. Explain formulas and code before asking them to use a library abstraction.
- The 12 teacher files in `references/` are read-only source material. Prioritize their sequence and record specific page/cell references in `docs/TEACHER_MATERIALS.md`. Mark external robotics/CV topics explicitly as supplemental.
- Keep teaching notebooks separate from product source. Do not claim a lesson or hardware function works until there is a relevant test result.
- Phase 0 has been accepted. Teach Phase 1 in small tested lessons; do not implement the full phase at once.
- On each lesson/algorithm, name the relevant teacher source and exact pages/cells, explain the original teacher code first, then theory/formulas, then the project adaptation and differences. Label material not present in the 12 course sources as `KIẾN THỨC BỔ SUNG`.
- Use the official CPython 3.14.10 interpreter installed per-user without changing MSYS2; keep the project virtual environment in `.venv`. Install only dependencies needed for the current lesson.

## Hardware and safety

- Read and preserve `firmware/original_ps2.ino`; do not overwrite or delete it. Preserve the known pin map and `speed_run_smooth` behavior when deriving future firmware.
- Never energize motors or servos during software tests. Use a mock controller until an explicit hardware test plan is prepared.
- Do not assume servo mechanics, arm DOF/link lengths, motor driver type, or auxiliary-motor purpose. Measure and verify before choosing kinematics or changing firmware.
- Keep manual PS2 and automatic serial modes independent. A PS2 error must not disable AUTO. Validate serial commands, angle/speed limits, timeout, watchdog and safe fault state before actuation.
- Do not power the three servos from the Nano 5V pin. Consider load retention before any emergency servo action.

## Architecture and data

- Keep modules focused; do not put the product pipeline entirely in `main.py` or create empty placeholder trees.
- Use configuration for camera/serial settings, safety limits, bins and default sorting rules. Target selection and destination selection must remain independent.
- Preserve five custom classes and their IDs: `0 cube`, `1 bottle`, `2 box`, `3 can`, `4 ball`. COCO IDs are a separate label space.
- Keep datasets, model weights, virtual environments, secrets and private teacher material out of Git.
- Prefer type hints, dataclasses when useful, logging, pathlib, and explicit error handling.

## Progress

- Update `docs/PROGRESS.md` after each study session. Distinguish written code from verified behavior and record unresolved issues and next steps.
- Keep architecture, hardware facts and learning order in the corresponding `docs/` files. Avoid copying or editing original course artifacts.
