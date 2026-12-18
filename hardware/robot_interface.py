"""
robot_interface.py — the contract between the laptop "brain" and a robot "body".

Everything in navigation/ (mapping, path planning, AI) talks ONLY to RobotInterface.
Two implementations will exist:

    SimRobot   (simulation/)  — a virtual body in a Pygame world
    WifiRobot  (hardware/)    — the real control ESP32 over Wi-Fi

Design rules
------------
1. RAW DATA ONLY. The interface returns what the real hardware can measure:
   encoder ticks, ultrasonic distances, battery voltage. It never returns the
   robot's true position. SimRobot knows the true pose, but it must NOT leak it
   through this interface. Otherwise the navigation code will work in the
   simulation and fail on the real robot. Pose estimation is the brain's job.

2. SI UNITS. Distances are in metres, angles in radians, time in seconds.
   Angles are measured counter-clockwise, and 0 = straight ahead of the robot.

3. SAFETY LIVES ON THE ROBOT. The control ESP32 runs its own reflex:
   "obstacle closer than the stop distance -> stop the motors". The brain can't
   turn it off. It can only see that it fired (RobotStatus.safety_stopped).
   Wi-Fi can lag or drop, so the brain must never be the only thing that
   prevents a crash.

4. OPEN-LOOP MOTOR COMMANDS (for now). Wheel commands are normalised to
   [-1.0, 1.0], meaning a fraction of full motor power, NOT m/s. The robot
   can't hold an exact speed until we have encoder-based speed control
   (PID) on the ESP32. When we do, add set_wheel_velocities() in m/s.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------- data types

@dataclass(frozen=True)
class RangeReading:
    """One ultrasonic measurement."""
    angle: float                 # rad, sensor direction relative to robot heading
    distance: Optional[float]    # m; None = no echo (nothing in range, or a bad reflection)
    timestamp: float             # s, robot clock


@dataclass(frozen=True)
class Scan:
    """One servo sweep, like a slow, coarse, noisy 2D lidar scan.

    The robot should be standing still during a scan. A real sweep takes about
    a second, so readings taken while moving don't line up with each other.
    """
    readings: list[RangeReading] = field(default_factory=list)


@dataclass(frozen=True)
class EncoderTicks:
    """Cumulative encoder counts since power-on (they only reset on reboot).

    The brain computes the change between two calls and turns it into
    distance using config.TICKS_PER_REV and config.WHEEL_DIAMETER.
    """
    left: int
    right: int
    timestamp: float             # s, robot clock


@dataclass(frozen=True)
class RobotStatus:
    safety_stopped: bool         # True if the on-board reflex stopped the motors
    battery_voltage: float       # V; 2x18650 is about 8.4 V full, about 6.4 V empty
    connected: bool              # False if the link to the body was lost


# ------------------------------------------------------------- the contract

class RobotInterface(ABC):
    """Abstract robot body. The navigation code depends only on this class."""

    # --- motion ---------------------------------------------------------

    @abstractmethod
    def set_wheel_commands(self, left: float, right: float) -> None:
        """Set motor power for each wheel, in [-1.0, 1.0].

        Positive = forward. Values outside the range are clipped.
        Examples: (0.5, 0.5) = forward, (-0.4, 0.4) = turn left in place.
        The command stays active until the next call, or until the
        robot's own watchdog stops it (see stop()).
        """

    @abstractmethod
    def stop(self) -> None:
        """Stop both motors immediately.

        The real robot also stops by itself if it gets no command for a
        while (a watchdog timeout, e.g. 0.5 s). That way a crashed laptop
        script can't leave it driving.
        """

    # --- sensing --------------------------------------------------------

    @abstractmethod
    def read_front_distance(self) -> Optional[float]:
        """One quick reading in the servo's current direction, in metres (None = no echo)."""

    @abstractmethod
    def scan(self, start_angle: float, end_angle: float, step: float) -> Scan:
        """Sweep the servo from start_angle to end_angle (rad) and measure at each step.

        Blocks until the sweep is done. The servo range is limited to
        about [-pi/2, +pi/2]. Example: scan(-pi/2, pi/2, radians(10)) -> 19 readings.
        """

    @abstractmethod
    def read_encoders(self) -> EncoderTicks:
        """Return the cumulative encoder counts."""

    @abstractmethod
    def get_status(self) -> RobotStatus:
        """Return the safety-stop flag, battery voltage and link state."""

    # --- lifecycle ------------------------------------------------------

    def connect(self) -> None:
        """Open the connection (Wi-Fi socket, sim window...). Default: nothing to do."""

    def close(self) -> None:
        """Stop the motors and release resources."""
        self.stop()

    def __enter__(self) -> "RobotInterface":
        self.connect()
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class CameraInterface(ABC):
    """The camera is a separate board (ESP32-CAM), so it gets its own interface."""

    @abstractmethod
    def get_frame(self):
        """Return the latest frame as an HxWx3 uint8 numpy array (RGB), or None."""
