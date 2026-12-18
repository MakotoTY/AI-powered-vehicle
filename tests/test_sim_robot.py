"""Tests for SimRobot motion and encoders. Run from the repo root: python -m pytest"""

import math

import pytest

import config
from simulation.sim_robot import SimRobot
from simulation.world import World


def ideal_robot(world=None, x=1.0, y=2.5, theta=0.0):
    """A robot with no motor mismatch and no slip, so results are exact."""
    world = world or World(5.0, 5.0)
    return SimRobot(world, x, y, theta, motor_mismatch=0.0, slip_std=0.0)


def drive(robot, left, right, seconds):
    """Send the command every step, the way a real control loop would."""
    for _ in range(round(seconds / config.SIM_DT)):
        robot.set_wheel_commands(left, right)
        robot.step()


def test_drives_straight_and_encoders_match_distance():
    robot = ideal_robot()
    drive(robot, 1.0, 1.0, 1.0)
    x, y, theta = robot.true_pose
    travelled = x - 1.0
    assert 0.3 < travelled < config.MAX_WHEEL_SPEED      # slower than max because of the start-up lag
    assert y == pytest.approx(2.5)
    assert theta == pytest.approx(0.0)
    ticks = robot.read_encoders()
    assert ticks.left == ticks.right
    assert ticks.left * config.METERS_PER_TICK == pytest.approx(travelled, abs=config.METERS_PER_TICK)


def test_turns_left_in_place():
    robot = ideal_robot()
    drive(robot, -1.0, 1.0, 0.5)
    x, y, theta = robot.true_pose
    assert (x, y) == pytest.approx((1.0, 2.5))
    assert theta > 0.5                                    # counter-clockwise = left
    ticks = robot.read_encoders()
    assert ticks.left < 0 < ticks.right


def test_small_commands_are_inside_the_deadband():
    robot = ideal_robot()
    drive(robot, 0.1, 0.1, 1.0)
    assert robot.true_pose == pytest.approx((1.0, 2.5, 0.0))
    assert robot.read_encoders().left == 0


def test_watchdog_stops_motors_without_fresh_commands():
    robot = ideal_robot()
    robot.set_wheel_commands(1.0, 1.0)                    # sent once, never again
    for _ in range(round(3.0 / config.SIM_DT)):
        robot.step()
    travelled = robot.true_pose[0] - 1.0
    assert travelled < config.MAX_WHEEL_SPEED * (config.WATCHDOG_TIMEOUT + 0.3)


def test_wall_stops_robot_but_encoders_keep_counting():
    world = World(5.0, 5.0)
    world.add_box(2.0, 2.0, 0.2, 1.0)                     # wall face at x = 2.0
    robot = ideal_robot(world)
    drive(robot, 1.0, 1.0, 5.0)
    x = robot.true_pose[0]
    assert x < 2.0 - config.ROBOT_RADIUS                  # never inside the wall
    assert x > 2.0 - config.ROBOT_RADIUS - 0.02           # but got right up to it
    assert robot.bumped
    encoder_distance = robot.read_encoders().left * config.METERS_PER_TICK
    assert encoder_distance > 1.5                         # encoders "think" it went much further


def test_weaker_right_motor_makes_robot_curve_right():
    world = World(5.0, 5.0)
    robot = SimRobot(world, 1.0, 2.5, 0.0, motor_mismatch=0.05, slip_std=0.0)
    drive(robot, 1.0, 1.0, 2.0)
    assert robot.true_pose[2] < -0.05                     # clockwise drift


def test_cannot_start_inside_a_wall():
    with pytest.raises(ValueError):
        SimRobot(World(5.0, 5.0), 0.05, 2.5)
