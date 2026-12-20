# Auto-Explorer — AI-powered vehicle

A small 2WD robot car that explores a room on its own: it drives, measures distances
with an ultrasonic sensor, builds a map and plans paths. The "brain" runs on a laptop
and talks to the robot over Wi-Fi; the robot itself is an ESP32 that drives the motors,
reads the sensors and keeps a safety reflex of its own.

Hardware: **OSOYOO Espro 2WD Smart Robot Car** (ESP32 + L293DD motor driver,
TT motors, ultrasonic sensor on an SG90 servo, MPU6050 gyro). Wiring and pin map:
[`hardware/PINOUT.md`](hardware/PINOUT.md).

## Idea: one brain, two bodies

```
              navigation code (mapping, path planning, AI)
                              │
                       RobotInterface          ← hardware/robot_interface.py
                     ┌────────┴────────┐
                 SimRobot           WifiRobot
           (virtual body,         (real ESP32
            simulation/)           over Wi-Fi)
```

The navigation code only ever talks to `RobotInterface`, so the same code can be
developed in the simulation and then run on the real car. The interface returns only
what real hardware can measure (encoder ticks, distances, battery voltage), never the
robot's true position, so the simulation can't make the brain "cheat".

## Project layout

| Path | What it is |
|---|---|
| `config.py` | Physical parameters (wheel size, speeds, encoder ticks…). Values marked PLACEHOLDER get replaced with real measurements |
| `hardware/robot_interface.py` | The contract between brain and body, plus data types (`Scan`, `EncoderTicks`, `RobotStatus`) |
| `hardware/PINOUT.md` | Kit contents, parts still needed, wiring and pin map |
| `simulation/world.py` | 2D arena made of wall segments; collision checks |
| `simulation/sim_robot.py` | Virtual robot: differential drive, motor deadband and lag, weaker right motor, wheel slip, encoders, watchdog |
| `tests/` | pytest tests for the simulated robot |

## Running the tests

Python 3.9+ and pytest:

```bash
pip install pytest
python -m pytest
```

## Roadmap

- [x] Robot interface (brain ↔ body contract)
- [x] Simulated world with walls and obstacles
- [x] Simulated motion and encoders, with realistic imperfections
- [ ] Simulated ultrasonic sensor (`read_front_distance`, `scan`) and safety stop
- [ ] Pygame renderer to watch the robot
- [ ] Odometry: estimate the pose from encoders (+ gyro)
- [ ] Occupancy-grid map from ultrasonic scans
- [ ] Path planning and autonomous exploration
- [ ] ESP32 firmware + `WifiRobot` for the real car
- [ ] Camera phase (ESP32-CAM)
