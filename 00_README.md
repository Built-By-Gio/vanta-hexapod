# VANTA

An 18-servo hexapod robot: ESP32-S3 brain, two PCA9685 servo drivers, MG995 servos, 3D-printed body (frame and legs based on ggldnl's Hexapod-Hardware, see `07_DOCS/CREDITS.md`). Driven with an Xbox controller over Bluetooth. A Waveshare ESP32-S3 camera board and a phone page add vision: spotting people who have fallen, hand signals, follow and search modes.

This folder holds only the current version of everything (organised 2026-12-01). Older versions were left out on purpose.

## What's where

| Folder | What's inside |
|---|---|
| `01_PRINT/1_body_current` | **The parts to print now:** riser, top deck with camera wall + snap lugs, snap-on hull v4 |
| `01_PRINT/2_frame_and_legs` | Base, stiffeners, battery mount, electronics plate, femurs, tibias, brackets, servo caps (+2 is the one used; other sizes in `other_cap_sizes`), leg armour, the Bambu A1 `.3mf` plate, silver logo parts |
| `01_PRINT/3_extras` | Power switch + fuse bracket |
| `02_FIRMWARE/vanta_hexapod_pad` | **Main robot firmware** (walking, dance, climbing, injured-leg walk, learned walk, follow/search modes) |
| `02_FIRMWARE/vanta_cam` | **Camera board firmware** (stream + phone page at `http://<ip>/vanta`) |
| `02_FIRMWARE/tests` | Servo check (wiggles each joint and names it), servo finder, camera-only test, camera-to-robot wire test, servo console |
| `03_VISION_AI` | Posture model training (synthetic data generator, trainer, model.json); its README explains the whole vision system |
| `04_WALK_SIM` | MuJoCo walking simulator, the learned walking brains, leg IK network |
| `05_CAD` | Blender rig, full robot model (`.glb`), deck/hull scripts, reference meshes used for fit checks, `cad_source_scripts.zip` (part-making scripts) and `parts_in_place_on_robot.zip` (every part positioned on the robot) |
| `06_ELECTRONICS` | Wiring diagrams, buy list, old Raspberry Pi carrier PCB (not used anymore) |
| `07_DOCS` | Assembly guide, overview, navigation plan, science fair proposal, original build notes |
| `08_APPLICATIONS` | MIT THINK proposal, Lockheed internship resume |
| `09_MEDIA` | Renders, simulation GIFs, previews |

## Quick facts

**Leg:** coxa 68 mm, femur 76.7 mm, tibia 101 mm. Limits: coxa ±35°, femur −80…85°, tibia −52…73°. Standing pose: foot 145 mm out from the coxa axis, 82.5 mm below the femur axis.

**Power:** 2S LiPo → switch + 20 A fuse → SBEC set to 6.0 V for the servos, 5 V buck for the ESP32. Camera board powered by a USB-C pigtail from the 5 V Wagos.

**Servo drivers:** driver 1 on SDA 8 / SCL 9, driver 2 on SDA 4 / SCL 5, both address 0x40. In the firmware, legs are numbered in the robot's own frame (stand behind it): 0 FL, 1 ML, 2 BL, 3 FR, 4 MR, 5 BR.
```
BOARD = {{2,2,2},{2,2,2},{2,2,2},{1,1,2},{1,1,1},{1,1,1}}
CH    = {{0,1,2},{4,5,3},{7,6,8},{0,1,15},{3,4,5},{6,7,8}}
```
(Gio names legs facing the robot from the front, so his "left" is the robot's right.)

**Camera link:** camera board GPIO43 (TX) → main ESP32 GPIO18, camera GPIO44 (RX) → main GPIO17, GND → GND, 3.3V not connected. No SD card in the camera board (it shares those pins).

**Arduino settings:**
- Main ESP32: ESP32S3 Dev Module, Bluepad32 board package.
- Camera board: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16MB, USB CDC On Boot = Enabled.
- If an upload says "No serial data received": hold BOOT, tap RESET, upload again.

**Hotspot:** the camera joins a phone hotspot (set the name and password at the top of `vanta_cam.ino`). Turn on Maximize Compatibility (2.4 GHz) or the ESP32 can't see it.

## Controls (Xbox controller)

| Input | Does |
|---|---|
| R2 | stand up |
| L2 | sit down and turn servos off |
| Left stick | walk / strafe (moving it also cancels any move or mode) |
| Right stick | turn |
| RB (hold) | slow |
| LB + right stick | lean the body |
| D-pad up/down | body height (in climb mode: step height) |
| D-pad left/right | walking speed |
| A | wave |
| B | dance |
| X | bow |
| Y | rear up |
| LB + A | climb mode on/off (in climb mode, A climbs one step while you hold the stick forward) |
| LB + X | follow mode |
| LB + Y | search mode |
| Left stick click | learned walk (from the simulator) on/off |
| Right stick click | leg maths: trig or neural network |
| View | injured leg: all six → rear-left out → rear-right out |
| Menu | servos off |

Serial Monitor (115200) also works: `u` stand, `d` sit, `w/b/l/r` walk, space stop, `v g o q` moves, `h` climb, `a` one step, `y` learned walk, `i` injured leg, `F` follow, `S` search, `p` print calibration, `1`–`6` + `c/f/t` + `+/-` to calibrate a joint.

**Hand signals** (hold 1 s in front of the camera): ✌️ follow · ☝️ search · ✋ stop · 👍 I'm OK (clears an alarm) · 🤟 dance.

## Status (updated 2026-12-01)

Works on the robot: walking, turning, height/speed, moves, dance, calibration, servo check.

Built but not yet run on hardware:
- Climb mode and climb-one-step (tested in the simulator).
- Learned walk and injured-leg walk (tested in the simulator).
- Camera firmware, phone page, follow/search modes (code checked, not run).
- Top deck with camera wall + snap-on hull v4 (fit checked in 3D against the base, plate, riser, deck and camera; not printed yet).

Next steps:
1. Print the riser, top deck and hull in `01_PRINT/1_body_current`. Check the lens hole lines up: the lens middle should be about 20 mm above the deck.
2. Flash `vanta_cam`, open the page on the phone, check the picture and the hand signals.
3. Record real training data with the page (lying / standing / sitting / arm up) and retrain: this is the MIT THINK experiment.
4. Try follow and search slowly, with a hand on the controller.

Full design notes live in the claude.ai project **Vanta** (PINOUT, VISION, HULL_V4_SNAP, TOP_DECK_V3, CAMERA_PLAN, CLIMB, SIM_AND_LEARNED_WALK, PCB_HANDOFF, HANDOFF).
