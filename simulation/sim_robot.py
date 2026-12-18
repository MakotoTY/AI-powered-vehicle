"""
sim_robot.py — a virtual Auto-Explorer body that implements RobotInterface.

This commit covers MOTION and ENCODERS only. The ultrasonic sensor
(read_front_distance, scan) and the safety stop come in the next step.

Model and its assumptions (it's deliberately simple, not a physics engine):

  * Differential drive. Two wheels on one axle, WHEEL_BASE apart. The robot
    moves at v = (v_left + v_right) / 2 and turns at
    omega = (v_right - v_left) / WHEEL_BASE.
  * Motors are open-loop. A command in [-1, 1] maps to a target wheel speed.
    Commands inside the deadband do nothing, and the wheel speed approaches
    its target with a first-order lag (it can't jump instantly).
    The right motor is a bit weaker (MOTOR_MISMATCH), so equal commands make
    the robot curve, just as on the real robot.
  * Encoders count the wheel's ROTATION. The robot's GROUND motion is that
    rotation plus random slip. So the encoders are never quite right about
    where the robot went, and the brain's position estimate will drift.
  * Collisions: the robot is a circle (ROBOT_RADIUS). If a step would hit a
    wall, the robot doesn't move forward, BUT THE WHEELS KEEP SPINNING AND
    THE ENCODERS KEEP COUNTING, as on a real robot pushing against a wall.
    The brain must not trust encoders alone.
  * Watchdog: if no command arrives for WATCHDOG_TIMEOUT, the motors stop.
    This mirrors the ESP32 firmware.

The robot's TRUE pose is available through the `true_pose` property, but
only for the renderer and for tests. Navigation code must never use it
(see the design rules in hardware/robot_interface.py).
"""

from __future__ import annotations

import math
import random
from typing import Optional

import config
from hardware.robot_interface import (
    EncoderTicks,
    RobotInterface,
    RobotStatus,
    Scan,
)
from simulation.world import World


class SimRobot(RobotInterface):

    def __init__(
        self,
        world: World,
        x: float,
        y: float,
        theta: float = 0.0,
        *,
        motor_mismatch: float = config.MOTOR_MISMATCH,
        slip_std: float = config.WHEEL_SLIP_STD,
        seed: Optional[int] = None,
    ):
        if world.collides(x, y, config.ROBOT_RADIUS):
            raise ValueError(f"start position ({x}, {y}) is inside or touching a wall")
        self.world = world
        self._x, self._y, self._theta = x, y, theta   # TRUE pose, hidden from the brain
        self._motor_mismatch = motor_mismatch
        self._slip_std = slip_std
        self._rng = random.Random(seed)               # seed -> repeatable runs

        self._commands = [0.0, 0.0]        # [left, right] in [-1, 1]
        self._wheel_speeds = [0.0, 0.0]    # [left, right] wheel surface speed, m/s
        self._ticks = [0.0, 0.0]           # exact rotation, in ticks (fractions kept)
        self._time = 0.0
        self._last_command_time = 0.0
        self.bumped = False                # True while pushing against a wall (sim info only)

    # ============================================== RobotInterface: motion

    def set_wheel_commands(self, left: float, right: float) -> None:
        self._commands = [_clip(left), _clip(right)]
        self._last_command_time = self._time

    def stop(self) -> None:
        self._commands = [0.0, 0.0]

    # ============================================= RobotInterface: sensing

    def read_encoders(self) -> EncoderTicks:
        # A real encoder only counts whole ticks, so drop the fractions.
        return EncoderTicks(
            left=math.floor(self._ticks[0]),
            right=math.floor(self._ticks[1]),
            timestamp=self._time,
        )

    def get_status(self) -> RobotStatus:
        # Battery isn't simulated yet; report a healthy constant.
        return RobotStatus(safety_stopped=False, battery_voltage=8.0, connected=True)

    def read_front_distance(self) -> Optional[float]:
        raise NotImplementedError("ultrasonic sensor comes in the next step")

    def scan(self, start_angle: float, end_angle: float, step: float) -> Scan:
        raise NotImplementedError("ultrasonic sensor comes in the next step")

    # ================================================ simulation-only API

    @property
    def time(self) -> float:
        return self._time

    @property
    def true_pose(self) -> tuple[float, float, float]:
        """(x, y, theta) ground truth. FOR THE RENDERER AND TESTS ONLY."""
        return self._x, self._y, self._theta

    def step(self, dt: float = config.SIM_DT) -> None:
        """Advance the physics by dt seconds."""
        self._time += dt

        # 1. Watchdog: no recent command -> motors off (like the firmware).
        if self._time - self._last_command_time > config.WATCHDOG_TIMEOUT:
            self._commands = [0.0, 0.0]

        # 2. Motors: move each wheel's speed toward its target with a lag.
        alpha = 1.0 - math.exp(-dt / config.MOTOR_TIME_CONSTANT)
        strength = [1.0, 1.0 - self._motor_mismatch]          # right motor weaker
        for i in (0, 1):
            target = _command_to_speed(self._commands[i]) * strength[i]
            self._wheel_speeds[i] += (target - self._wheel_speeds[i]) * alpha

        # 3. Encoders: count how far each wheel ROTATED.
        rotated = [s * dt for s in self._wheel_speeds]        # m of wheel surface
        for i in (0, 1):
            self._ticks[i] += rotated[i] / config.METERS_PER_TICK

        # 4. Ground motion = rotation + random slip.
        d_left, d_right = (r * (1.0 + self._rng.gauss(0.0, self._slip_std)) for r in rotated)

        # 5. Differential-drive kinematics (midpoint integration).
        distance = (d_left + d_right) / 2.0
        d_theta = (d_right - d_left) / config.WHEEL_BASE
        mid_heading = self._theta + d_theta / 2.0
        new_x = self._x + distance * math.cos(mid_heading)
        new_y = self._y + distance * math.sin(mid_heading)
        new_theta = _wrap_angle(self._theta + d_theta)

        # 6. Collision: a circle can always rotate in place, but it can't
        #    move into a wall. The wheels have already spun (step 3), so the
        #    encoders count anyway.
        if self.world.collides(new_x, new_y, config.ROBOT_RADIUS):
            self.bumped = True
            self._theta = new_theta
        else:
            self.bumped = False
            self._x, self._y, self._theta = new_x, new_y, new_theta


# ---------------------------------------------------------------- helpers

def _clip(value: float) -> float:
    return max(-1.0, min(1.0, value))


def _command_to_speed(command: float) -> float:
    """Map a command in [-1, 1] to a wheel speed in m/s, with a deadband.

    |command| <= DEADBAND -> 0. Above it, speed rises linearly so that
    command 1.0 gives MAX_WHEEL_SPEED.
    """
    magnitude = abs(command)
    if magnitude <= config.MOTOR_DEADBAND:
        return 0.0
    fraction = (magnitude - config.MOTOR_DEADBAND) / (1.0 - config.MOTOR_DEADBAND)
    return math.copysign(fraction * config.MAX_WHEEL_SPEED, command)


def _wrap_angle(angle: float) -> float:
    """Keep an angle in (-pi, pi]."""
    return math.atan2(math.sin(angle), math.cos(angle))
