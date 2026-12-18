"""
world.py — the 2D environment: a rectangle with walls and box obstacles.

Coordinates: metres. The origin is the bottom-left corner, x points right,
y points up, and angles are counter-clockwise from the +x axis (normal maths
convention). Pygame's y axis points DOWN; the renderer flips it.
Nothing outside the renderer should have to care about that.

Every obstacle is stored as a list of line segments (walls). Segments are
enough for collisions now and for ray-casting the ultrasonic sensor later.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Wall:
    """A straight wall segment from (x1, y1) to (x2, y2)."""
    x1: float
    y1: float
    x2: float
    y2: float


def point_segment_distance(px: float, py: float, wall: Wall) -> float:
    """Shortest distance from point (px, py) to a wall segment."""
    dx, dy = wall.x2 - wall.x1, wall.y2 - wall.y1
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:                      # degenerate wall: a single point
        return math.hypot(px - wall.x1, py - wall.y1)
    # Project the point onto the segment's line, clamped to the segment's ends.
    t = ((px - wall.x1) * dx + (py - wall.y1) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    closest_x, closest_y = wall.x1 + t * dx, wall.y1 + t * dy
    return math.hypot(px - closest_x, py - closest_y)


class World:
    """A rectangular arena with outer walls plus any number of obstacles."""

    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height
        self.walls: list[Wall] = []
        self.add_box(0.0, 0.0, width, height)  # outer boundary

    def add_wall(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.walls.append(Wall(x1, y1, x2, y2))

    def add_box(self, x: float, y: float, w: float, h: float) -> None:
        """Add a rectangular obstacle with its bottom-left corner at (x, y)."""
        self.add_wall(x, y, x + w, y)
        self.add_wall(x + w, y, x + w, y + h)
        self.add_wall(x + w, y + h, x, y + h)
        self.add_wall(x, y + h, x, y)

    def collides(self, x: float, y: float, radius: float) -> bool:
        """True if a circle at (x, y) with this radius touches any wall."""
        return any(point_segment_distance(x, y, w) < radius for w in self.walls)


def make_test_room() -> World:
    """A 3 m x 2 m room with a few obstacles, for quick experiments."""
    world = World(3.0, 2.0)
    world.add_box(1.0, 0.0, 0.15, 0.9)     # wall sticking out from the bottom
    world.add_box(1.9, 1.1, 0.15, 0.9)     # wall hanging from the top
    world.add_box(2.4, 0.4, 0.30, 0.30)    # a box
    return world
