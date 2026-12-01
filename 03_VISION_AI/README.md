# VANTA vision

Three pieces:

| Folder | Runs on | Does |
|---|---|---|
| `vanta_cam/` | camera board (Waveshare ESP32-S3-CAM) | streams the camera, serves the phone page at `http://<ip>/vanta`, passes commands to the main ESP32 |
| `vanta_hexapod_pad/` | main ESP32 | the robot firmware, now with follow / search modes driven by the camera |
| `train/` | your PC (Python + numpy) | makes the posture model the phone page uses |

## How it fits together

```
OV5640 -> camera board --Wi-Fi (hotspot)--> iPhone page: MediaPipe pose + hand signals + our posture model
                ^                                   |
                |  /vanta/cmd?c=MODE FOLLOW, T 0.2 0.6 P, ALERT DOWN ...
                +-----------------------------------+
camera board GPIO43/44 --UART wire--> main ESP32 GPIO18/17 --> walking code, 18 servos
```

The phone does the heavy work because it's far faster than an ESP32. The robot only gets small text lines.

## Upload

1. **Camera board:** open `vanta_cam/vanta_cam.ino`. Tools: ESP32S3 Dev Module, PSRAM **OPI PSRAM**, Flash **16MB**, USB CDC On Boot **Enabled**. Upload. Serial Monitor shows `Open on your phone: http://172.20.10.x/vanta`.
2. **Main ESP32:** upload `vanta_hexapod_pad/vanta_hexapod_pad.ino` (same settings as always).
3. **Wire:** camera GPIO43 -> main GPIO18, camera GPIO44 -> main GPIO17, GND -> GND. 3.3V not connected.
4. **iPhone:** Personal Hotspot with **Maximize Compatibility** on. Open the address in Safari, tap **START** (also unlocks the alarm sound).

## Using it

- Stand VANTA up first (R2). Modes only run while it's standing.
- **Follow:** peace sign held 1 s, the Follow button, or **LB + X** on the controller. It turns toward the closest person and keeps about 3 m away.
- **Search:** point up held 1 s, the Search button, or **LB + Y**. It turns a quarter turn at a time, pausing so the camera gets sharp frames, walks ahead a bit after a full circle, and walks up to anyone it sees lying down. Then it stops and the phone alarms (FOUND).
- **Stop:** open palm held 1 s, the Stop button, the same LB combo again, or just move a stick (the sticks always win).
- **Thumbs up** clears an alarm. **Rock on** (🤟) makes it dance.
- **Person down alarm:** someone classified as lying for 3 s. **Waving alarm:** a hand above the shoulders swinging side to side for 1.5 s. Red screen, beeps, spoken warning, controller rumbles.
- Serial Monitor on the main ESP32: `F` toggles follow, `S` toggles search, space stops.

## First-time checks

- **Picture sideways or upside down:** use the rotate menu on the page (it's saved).
- **Turns the wrong way in follow:** stand to its right. If it turns left, tap **Mirror**.
- **Follows too close / too far:** change `FOLLOW_SIZE` in the main firmware (bigger = closer).

## The model, honestly

The posture model (standing / sitting / lying / arm up) was trained on 80,000 synthetic stick figures seen from 8 cm to head height, mostly from VANTA's eye level. It scores 99.8% on synthetic test poses, but that number means little: real people look different. Its real accuracy is unknown until you test it.

To make it real (this is the THINK experiment):

1. On the page, tap **Lying** and have someone lie on the floor in different spots and positions while VANTA watches. Tap again to stop. Do the same for Standing, Sitting, Arm up. Aim for a few hundred samples each, from different rooms and distances.
2. **Download recordings**, put the JSON files in `train/`.
3. `python train.py vanta_data_*.json` prints accuracy on recordings it never trained on, before vs after.
4. `python make_header.py` writes `vanta_cam/model_json.h`. Re-upload the camera board.

GPS: iPhone Safari only gives a page your location over HTTPS, and the camera board serves plain HTTP, so the alarm says VANTA is within Wi-Fi range of the phone instead of showing coordinates. A GPS pin needs the page moved to HTTPS later.
