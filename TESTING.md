# Testing status

A running list of what is finished and how each part was tested. Update it with every change.
The Windows app shows this same file on its **Testing status** page.

Last updated: 2026-12-13 · 19 automated tests, all passing · firmware compiles for ESP32-S3 and Arduino Mega 2560 ·
no real hardware built yet.

## Finished and tested

| Area | Status | How it was checked |
|---|---|---|
| Simulated hand: fingers, tendons, springs, contact | Tested | Rendered open, relaxed and fist poses and checked curl angles; checked that the ball, egg and door handle can each be gripped. |
| Stage 1, meet the body: finds the scrambled wiring | Passes | `test_finds_hidden_wiring_on_several_hands`: motor line, direction and sensor line match the hidden wiring on hands 1, 2, 3 and 7. `tools/figures.py`: 6 of 6 hands. |
| Stage 1, sensor calibration against the camera | Passes | `test_sensor_calibration_agrees_with_camera`: fit quality above 0.8 for every finger. |
| Stage 2, practice | Passes | `test_reaches_poses_within_a_few_degrees`: last 8 tries average under 4°. Six hands average about 1.5° (docs/img/practice.png). |
| Stage 3, watch a demo | Tested | Headless runs on several hands: open pose, closed pose, timing and lead finger extracted from the video's 21 points. |
| Stage 4, grab: egg with force sensors | Passes | `test_egg_with_force_sensors_never_cracks`: mastered, no cracks, no safety stops. 6 hands: 3.0 attempts, 0 eggs cracked. |
| Stage 4, grab: egg without force sensors | Passes | `test_egg_without_sensors_learns_from_mistakes`: mastered within 8 attempts. 6 hands: 5.2 attempts, 1.8 eggs cracked. |
| Stage 4, grab: ball and door handle | Passes | `test_door_handle_and_ball`: last three attempts held. 36 of 36 grab runs mastered across objects, hands and sensor options (docs/results.json). |
| Stage 5, assist | Passes | `test_waits_when_person_changes_mind_and_helps_when_they_mean_it`. |
| Safety layer between the AI and the motors | Passes | `test_force_limit_stops_motors`, `test_power_is_capped`, `test_emergency_stop`. |
| Serial protocol: parsing and the pressure-sensor curve | Passes | `test_parse_lines`, `test_fsr_curve_round_trip`. |
| Emulated microcontroller over the protocol | Passes | `test_serial_body_moves_a_finger_through_the_emulator`, `test_watchdog_stops_motors_when_the_pc_goes_quiet`. |
| Handshake between the PC and the firmware | Passes | `test_handshake_identifies_the_firmware` and `test_handshake_rejects_a_silent_device` (emulator). |
| Calibration by hand: register sensors, assign motors | Passes | `test_profile_matches_hidden_wiring`: the same steps a person does in the app find every sensor, motor and direction. |
| Driving fingers, preset poses, position memory | Passes | `test_presets_reach_their_targets` (within 6 % of range) and `test_position_memory_is_repeatable` (within 6 %). The app's own memory test: 0.9 % average. |
| Engine server (JSON lines to the app) | Tested | Piped commands by hand: run, stop and quit mid-run, drive, pulse, connect to the emulator, connect to a missing port (clean error), reset. |
| Windows app | Tested | Builds with 0 warnings (.NET 11, Windows 11). Screenshot mode drove a full learning run, the calibration steps, the memory test and every page. |
| Windows release zip (one self-contained exe) | Tested | Unzipped into an empty folder and ran the screenshot mode from there: the engine and board list load from beside the exe, a full learning run and the calibration steps complete. Found and fixed: the first build looked for the engine in the exe's temporary unpack folder. |
| Firmware compiles | Tested | ESP32-S3 (Espressif core 4.0.0, `esp32:esp32:esp32s3`, native USB CDC on boot): 352,577 bytes of flash (26 %), 25,040 bytes of RAM (7 %), no warnings with all warnings on. Arduino Mega 2560 (`arduino:avr:mega`): 8,620 bytes of flash, 1,217 bytes of RAM. |
| Wiring diagrams and pin file | Tested | Generated from tools/netlist.py and checked by eye; pins.h is what the firmware compiles against. |

## Not yet tested

| Area | Status | What is missing |
|---|---|---|
| Firmware on any real board | Not yet | ADC readings, the PCA9685 and INA219 drivers, the watchdog and the E-stop line have only been compile-checked. |
| The real hand | Not yet | Not built. Everything above runs on the simulator or the emulator. |
| USB detection with a real board | Not yet | The port scan and board list work, but only built-in ports were present when tested. |
| Real serial link | Not yet | Needs pyserial, which is not installed on the build PC. The same code is tested through the emulator. |
| MaixCAM script (vision/maixcam_hand.py) | Untested | Written from the MaixPy documentation; not run on a camera. |
| Webcam with MediaPipe (vision/webcam_mediapipe.py) | Untested | mediapipe is not installed on the build PC. |
| HuskyLens 2 | Not yet | The firmware forwards generic hand-point lines; a HuskyLens needs a small adapter that prints them. |
| Pressure readings in newtons | Not yet | The FSR curve is a starting point; calibrate with known weights. |

## Known limits of the simulator

- Fingers are chains of three joints; the thumb does not rotate across the palm.
- Objects are spheres and bars; grip force is a model of blocked motion, not measured.
- The camera has no lighting, blur or occlusion, and its hand points are always found.
- The person's arm in stage 5 is scripted.

## Running the tests

```
python -m unittest discover -s tests -v      (about 12 seconds, standard library only)
python tools/figures.py                       (the README numbers, about 40 seconds, needs matplotlib)
```
