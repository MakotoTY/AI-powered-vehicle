# Auto-Explorer — Hardware, Wiring & Pin Map (v0.2)

Status: **based on the kit we bought: OSOYOO Espro 2WD Smart Robot Car (model 2026003900).**
The pin numbers come from OSOYOO's Espro tutorials. Check them against the labels printed on the board before relying on them.

Sources: [kit parts list](https://osoyoo.com/2026/06/08/osoyoo-espro-all-in-one-esp32-smart-robot-car/) · [board pin map](https://osoyoo.com/2025/12/08/brief-introduction-osoyoo-esp32-motor-driver-board-v1-0) · [obstacle-avoidance lesson](https://osoyoo.com/2026/03/07/espro-robot-car-obstacle-avoidance)

## 1. What the kit gives us

| Part | In kit | Notes |
|---|---|---|
| Espro board: ESP32 + L293DD motor driver | yes | This **is** our control ESP32. Motors, servo, sensors and gyro plug straight in, so almost no wiring is needed |
| 2 TT gear motors + wheels + caster + acrylic chassis | yes | **No encoders** (see section 2) |
| Ultrasonic sensor + mount + SG90 servo | yes | Pre-wired slots, 180° sweep |
| MPU6050 gyro/accelerometer | yes | Not in our original plan. A big win for knowing how much the robot turned |
| IR obstacle sensor, 5-channel line-tracking sensor | yes | Tracking isn't needed for exploring. Its slot pins become our encoder pins |
| 2× 18650 2000 mAh + battery box + charger + voltmeter | yes | |
| Camera | **no** | ESP32-CAM still needed for the camera phase |

## 2. What we still need to buy

1. **Wheel encoders: needed now.** Without them there's no odometry, so no map and no path planning (the whole of Phase B). Two options:
   - **Cheap:** 2× optical slot speed sensors (LM393 modules) + 20-slot encoder discs that fit TT motor shafts. They give one pulse per slot, about 1 cm of travel per pulse on a 65 mm wheel. That's coarse, but the gyro covers turning.
   - **Better:** 2× TT motors with built-in Hall encoders (two channels, so they also detect direction, and have more pulses per turn). They cost more and need 2 more free pins.
2. **ESP32-CAM + ESP32-CAM-MB programmer board: can wait** until the camera phase.

No longer needed from the old list: a separate ESP32, the TB6612FNG driver, the buck converter, the Echo voltage divider, the servo, the ultrasonic sensor, batteries, the battery holder, wheels, the caster.

## 3. System layout

```
 2x 18650 ──> Espro board (ESP32 + L293DD)
                ├── motors (K1/K2 right, K3/K4 left)
                ├── servo (GPIO 32) ──> ultrasonic (Trig 18 / Echo 19)
                ├── MPU6050 slot (I²C 21/22)
                ├── encoders (our addition, GPIO 34/35)
                └── Wi-Fi ⇄ Laptop (Python brain: mapping, planning, AI)
 ESP32-CAM (later) ── Wi-Fi image stream ──> Laptop
```

The firmware on the Espro board does the motors, servo scan, encoder counting, watchdog and safety stop. Everything else runs on the laptop. This matches `robot_interface.py`.

## 4. Power

- The 2× 18650 box (about 7.4 V, 8.4 V full) feeds the Espro board.
- **The motors only run when the motor jumper cap is installed.** Pull the jumper while testing on the desk, so the robot can't drive off the table.
- The **5V / VIN / GND** header (top-right of the board) is an extra power output. It can power the ESP32-CAM later. Check the current draw first, because the camera's Wi-Fi bursts cause brownout resets on a weak supply.
- The L293DD is an older driver and loses roughly 1.5–2 V inside itself. Top speed will be lower than with the TB6612 we originally planned. That's fine for TT motors; just measure `MAX_WHEEL_SPEED` on the real robot.

## 5. Espro board pin map (pre-wired by OSOYOO)

| Function | ESP32 GPIO | Notes |
|---|---|---|
| Motor A dir 1 / dir 2 | **23 / 25** | L293 IN1 / IN2 |
| Motor A speed (PWM) | **16** | L293 ENA |
| Motor B dir 1 / dir 2 | **26 / 27** | L293 IN3 / IN4 |
| Motor B speed (PWM) | **17** | L293 ENB |
| Ultrasonic Trig / Echo | **18 / 19** | Powered from **3V3**, so Echo is already 3.3 V. **No voltage divider needed** |
| Servo signal | **32** | Servo powered from 5V |
| MPU6050 SDA / SCL | **21 / 22** | Dedicated slot, 3V3 |
| Line-tracking S1–S5 | 33, 35, 34, 39, 36 | We don't use the tracking module (see section 6) |
| IR receiver | 13 | For the remote control (not used) |
| Buzzer | 12 | Passive buzzer. Handy for beeping on a safety stop |
| Free pins | 2, 4, 5, 14, 15 | Careful: 2, 5 and 15 affect booting, and 14 outputs PWM while booting |

OSOYOO says: left motor goes to K3 or K4, right motor to K1 or K2. **Which of Motor A / Motor B is left isn't stated.** Find out with a 1-second test drive, then fix the naming in firmware.

## 6. Our additions

| Function | GPIO | Notes |
|---|---|---|
| Left encoder | **34** | Uses a tracking-module pin, which is free because we leave that module unplugged. Input-only pins are fine for sensors |
| Right encoder | **35** | Same as above. Power the LM393 modules from **3V3**, so their output is 3.3 V |
| Battery voltage (optional) | **33** | Divider BAT+ → 100 kΩ → GPIO33 → 47 kΩ → GND (8.4 V → 2.7 V). Must be an ADC1 pin: the free pins 2/4/5/14/15 are ADC2 and don't work while Wi-Fi is on |

If we ever want line tracking back, put the encoders on **4 and 14** instead.

**Single-channel encoders can't tell direction.** The firmware gives each tick the sign of the current motor command. That's wrong only when a wheel is pushed or coasts backwards. That's acceptable for now, and Hall encoders would fix it.

## 7. ESP32-CAM (later)

- Power: 5V + GND from the Espro 5V header, if the current is enough (section 4).
- Programming: ESP32-CAM-MB board (USB).
- No wired link to the Espro board is needed: both talk to the laptop over Wi-Fi.
- Mount the whole camera board on the servo bracket if it should sweep with the sensor, so only the power wires bend.

## 8. Open questions

- [ ] Encoders: cheap LM393 slot sensors, or TT motors with Hall encoders?
- [ ] Which motor channel (A/B) is the left wheel? (test drive)
- [ ] Does the kit's ultrasonic sensor measure reliably at 3.3 V? Test the range against a wall at 0.2 / 1 / 2 / 3 m.
- [ ] Measure the wheel diameter and wheel base → `config.py`.
- [ ] Where does the IR obstacle sensor plug in? Not in the pin table we found; check the kit manual.
