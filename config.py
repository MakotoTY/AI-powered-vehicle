"""
config.py — physical parameters of Auto-Explorer.

The simulation and the navigation code both read these numbers, so the virtual
robot and the brain's assumptions stay in sync.

Values marked PLACEHOLDER are guesses until the real parts arrive.
Measure the real robot and replace them; that is what makes the simulation useful.

Units: metres, seconds, radians.
"""

import math

# ----------------------------------------------------------------- robot body
WHEEL_DIAMETER = 0.065      # m    PLACEHOLDER: TT-motor wheel from the OSOYOO Espro kit; measure it
WHEEL_BASE = 0.135          # m    PLACEHOLDER: distance between the two wheels' contact points
ROBOT_RADIUS = 0.10         # m    PLACEHOLDER: smallest circle that contains the whole chassis
                            #      (the simulation treats the robot as this circle for collisions)

# --------------------------------------------------------------------- motors
# Open-loop model: command in [-1, 1] -> wheel speed. See simulation/sim_robot.py.
MAX_WHEEL_SPEED = 0.40      # m/s  PLACEHOLDER: wheel surface speed at command 1.0, measured ON THE FLOOR
                            #      (the kit's L293DD driver loses ~1.5-2 V, so the real value may be lower)
MOTOR_DEADBAND = 0.20       #      |command| below this doesn't move the wheel (friction, motor stall)
MOTOR_TIME_CONSTANT = 0.10  # s    how fast a wheel reaches a new speed (it can't change instantly)

# ------------------------------------------------------------------- encoders
TICKS_PER_REV = 20          #      PLACEHOLDER: 20-slot disc on a TT motor, one tick per slot
                            #      (about 1 cm of travel per tick: coarse). Hall-encoder motors give far more.
WHEEL_CIRCUMFERENCE = math.pi * WHEEL_DIAMETER
METERS_PER_TICK = WHEEL_CIRCUMFERENCE / TICKS_PER_REV

# ------------------------------------------- imperfections (simulation only)
# Real robots don't drive straight on equal commands, and odometry drifts.
# The brain must cope with this, so the simulation includes it on purpose.
MOTOR_MISMATCH = 0.05       #      right motor is 5% weaker than the left for the same command
WHEEL_SLIP_STD = 0.03       #      random difference between wheel rotation and ground motion
                            #      (relative std-dev, per wheel, per physics step)

# ----------------------------------------- safety (must match the ESP32 firmware)
WATCHDOG_TIMEOUT = 0.5      # s    motors stop if no command arrives for this long

# ----------------------------------------------------------------- simulation
SIM_DT = 0.02               # s    physics time step (50 Hz)
