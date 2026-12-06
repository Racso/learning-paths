"""Positions for the level map: steps climb from the bottom of the map towards the stars."""

import math
from dataclasses import dataclass
from itertools import pairwise

MAP_WIDTH = 400
ROW_HEIGHT = 120
MAP_PADDING = 70
SWAY = 120


@dataclass(frozen=True)
class NodePosition:
    x: float
    y: float


def node_positions(step_count: int) -> list[NodePosition]:
    height = map_height(step_count)
    return [
        NodePosition(
            x=MAP_WIDTH / 2 + SWAY * math.sin(index * 0.95),
            y=height - MAP_PADDING - index * ROW_HEIGHT,
        )
        for index in range(step_count)
    ]


def map_height(step_count: int) -> int:
    return 2 * MAP_PADDING + max(step_count - 1, 0) * ROW_HEIGHT


def trail_path(positions: list[NodePosition]) -> str:
    """An SVG path through every node, with vertical tangents so the trail curves like a road."""
    if not positions:
        return ""
    commands = [f"M {positions[0].x:.1f} {positions[0].y:.1f}"]
    for start, end in pairwise(positions):
        middle_y = (start.y + end.y) / 2
        commands.append(
            f"C {start.x:.1f} {middle_y:.1f}, {end.x:.1f} {middle_y:.1f}, {end.x:.1f} {end.y:.1f}"
        )
    return " ".join(commands)
