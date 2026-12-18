# Auto-Explorer — Wiring & Pin Map (draft v0.1)

Status: **draft — check it against the parts we actually buy before soldering.**
Boards assumed: **ESP32-DevKitC (ESP32-WROOM-32)** for control, **AI-Thinker ESP32-CAM** for the camera.

## 1. Power

```
2x 18650 (7.4 V nominal, 8.4 V full)
   │
   ├── [power switch] ──┬──> TB6612FNG  VM   (motor power, max 13.5 V)
   │                    │
   │                    └──> Buck converter 7.4 V -> 5 V (rated >= 3 A)
   │                              ├──> Control ESP32  5V / VIN pin
   │                              ├──> ESP32-CAM      5V pin
   │                              ├──> Servo          V+
   │                              └──> HC-SR04        VCC
   │
   Control ESP32 3V3 pin ──> TB6612FNG VCC (logic), encoder VCC

ALL GROUNDS CONNECTED TOGETHER (battery -, buck GND, both ESP32s, driver, servo, sensor).
```

- 470 µF capacitor across servo V+/GND, close to the servo (its current spikes reset the ESP32).
- 100 nF ceramic capacitor across each motor's terminals (reduces electrical noise).
- Don't power anything from USB and the battery at the same time unless the board allows it. Unplug the battery while flashing, or check the board's schematic first.

## 2. Control ESP32 (ESP32-DevKitC)

| Function | ESP32 GPIO | Connects to | Notes |
|---|---|---|---|
| Left motor PWM | **25** | TB6612 PWMA | PWM via LEDC, ~20 kHz |
| Left motor dir 1 | **26** | TB6612 AIN1 | |
| Left motor dir 2 | **27** | TB6612 AIN2 | |
| Right motor PWM | **13** | TB6612 PWMB | |
| Right motor dir 1 | **16** | TB6612 BIN1 | 16/17 are free on WROOM-32, **not on WROVER** modules |
| Right motor dir 2 | **17** | TB6612 BIN2 | |
| Driver enable | **23** | TB6612 STBY | **10 kΩ pull-down to GND** so the motors stay off while booting |
| Servo signal | **4** | Servo signal (orange/yellow) | 50 Hz PWM |
| Ultrasonic trigger | **19** | HC-SR04 TRIG | 3.3 V output is enough to trigger |
| Ultrasonic echo | **18** | HC-SR04 ECHO | **5 V output! Use a divider: ECHO -> 1 kΩ -> GPIO18 -> 2 kΩ -> GND.** Not needed with the 3.3 V HC-SR04P |
| Left encoder A | **34** | Encoder A | input-only pin, **no internal pull-up: add 10 kΩ to 3.3 V** if the encoder is open-collector |
| Left encoder B | **35** | Encoder B | same as above |
| Right encoder A | **36** (VP) | Encoder A | same as above |
| Right encoder B | **39** (VN) | Encoder B | same as above |
| Battery voltage | **32** | Divider: BAT+ -> 100 kΩ -> GPIO32 -> 47 kΩ -> GND | 8.4 V -> 2.7 V. Must be an ADC1 pin: ADC2 doesn't work while Wi-Fi is on |
| Status LED | **2** | on-board LED | |
| I²C SDA (reserved) | **21** | future IMU (e.g. MPU-6050) | for better turn measurement later |
| I²C SCL (reserved) | **22** | future IMU | |
| Spare | 33 | — | |

**Pins we deliberately avoid:**
- 6–11: connected to the flash chip. Using them crashes the board.
- 12: if it's pulled high at boot, the board won't start.
- 0, 5, 15: they affect boot mode.
- 14: outputs PWM during boot and could twitch a motor.

### TB6612FNG truth table (per motor)

| IN1 | IN2 | Result |
|---|---|---|
| 1 | 0 | forward |
| 0 | 1 | backward |
| 0 | 0 | coast (free spin) |
| 1 | 1 | brake |

If a wheel spins the wrong way, swap that motor's two wires **or** flip it in firmware. Don't rewire the pins.

## 3. ESP32-CAM (AI-Thinker)

The camera uses almost every pin. This board only streams images over Wi-Fi.

| Function | Pin | Notes |
|---|---|---|
| Power | 5V + GND | needs a solid 5 V supply. Weak power causes "brownout detector" resets |
| Programming | U0T (GPIO1), U0R (GPIO3), GPIO0 -> GND to flash | easiest with an **ESP32-CAM-MB** USB board |
| Flash LED | GPIO4 | can be used as a headlight. It's very bright and gets hot |

- It does **not** need a wired link to the control ESP32. Both boards talk to the laptop over Wi-Fi.
- If the camera sits on the servo, mount the whole ESP32-CAM board on the servo bracket. Then only the 5V/GND wires have to bend, not the fragile camera ribbon cable.

## 4. Open questions (decide before ordering)

- [ ] Exact motors: TT motor + encoder or N20 + encoder? (This decides the encoder voltage and ticks per revolution.)
- [ ] Servo model and real angle range. Cheap SG90s often only reach ~160°, not 180°.
- [ ] HC-SR04 (5 V, needs the divider) or HC-SR04P (3.3 V)?
- [ ] Wheel diameter and distance between the wheels. They go into `config.py` so the simulation matches.
