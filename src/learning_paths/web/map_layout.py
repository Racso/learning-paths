"""The Path as a night sky: module stars from top to bottom, and the sky around them.

The modules form the spine of a constellation. Around it go a few extra stars joined to it,
so it branches and closes loops like a real one, plus background stars and nebulae. All of
it comes from a seeded generator: the same path draws the same sky on every visit.
"""

import math
import random
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise

MAP_WIDTH = 400
ROW_HEIGHT = 120
MAP_PADDING = 70
SWAY = 105

LABEL_ROOM = 170
"""Horizontal room a module's label needs beside its star, in map units."""
BRANCH_CHANCE = 0.5
LOOP_CHANCE = 0.35
TIP_CHANCE = 0.4
BRIGHT_BACKGROUND_CHANCE = 0.1
LOOP_REACH = 130
STAR_CLEARANCE = 48
BACKGROUND_CLEARANCE = 26
EDGE = 20

STAR_COLOURS = ("#ffffff", "#ffffff", "#ffffff", "#fff4e0", "#cfe0ff", "#a9c4ff", "#ffc2a8")
NEBULA_COLOURS = ("#9966ff", "#1fa8a4", "#f33c2c", "#3852e0")


@dataclass(frozen=True, slots=True)
class NodePosition:
    x: float
    y: float


@dataclass(frozen=True, slots=True)
class SkyStar:
    """A decorative star; `joined` ones are part of the constellation's drawing."""

    x: float
    y: float
    size: float
    colour: str
    brightness: float
    twinkle_seconds: float
    delay_seconds: float
    joined: bool


@dataclass(frozen=True, slots=True)
class Nebula:
    x: float
    y: float
    width: float
    height: float
    colour: str
    opacity: float
    angle: float


@dataclass(frozen=True, slots=True)
class Sky:
    stars: list[SkyStar]
    lines: str
    """SVG path of the extra constellation lines (branches and loops)."""
    nebulae: list[Nebula]


def map_height(step_count: int) -> int:
    return 2 * MAP_PADDING + max(step_count - 1, 0) * ROW_HEIGHT


def node_positions(step_count: int, seed: int = 0) -> list[NodePosition]:
    """The modules, first at the top, swaying and slightly irregular like real stars."""
    rng = random.Random(seed)
    phase = rng.uniform(0, math.tau)
    return [
        NodePosition(
            x=_clamp(
                MAP_WIDTH / 2 + SWAY * math.sin(index * 0.95 + phase) + rng.uniform(-22, 22),
                0.2 * MAP_WIDTH,
                0.8 * MAP_WIDTH,
            ),
            y=MAP_PADDING + index * ROW_HEIGHT + rng.uniform(-14, 14),
        )
        for index in range(step_count)
    ]


def label_sides(positions: list[NodePosition]) -> list[bool]:
    """For each star, whether its label goes on the right: away from its lines, if it fits."""
    sides = []
    for index, here in enumerate(positions):
        neighbours = positions[max(index - 1, 0) : index + 2]
        pull = sum(n.x - here.x for n in neighbours)
        right = pull <= 0
        if right and MAP_WIDTH - here.x < LABEL_ROOM:
            right = False
        elif not right and here.x < LABEL_ROOM:
            right = True
        sides.append(right)
    return sides


def trail_path(positions: list[NodePosition]) -> str:
    """Straight segments between consecutive stars, as constellations are drawn."""
    return _segments(pairwise(positions))


def night_sky(positions: list[NodePosition], sides: list[bool], height: int, seed: int = 0) -> Sky:
    rng = random.Random(seed * 7919 + 17)
    labels = list(zip(positions, sides, strict=True))
    taken = list(positions)
    stars: list[SkyStar] = []
    edges: list[tuple[NodePosition, NodePosition]] = []

    for index, anchor in enumerate(positions):
        if rng.random() > BRANCH_CHANCE:
            continue
        branch = _free_spot(rng, anchor, taken, labels, height)
        if branch is None:
            continue
        taken.append(branch)
        stars.append(_star(rng, branch, joined=True, big=True))
        edges.append((anchor, branch))
        following = positions[index + 1] if index + 1 < len(positions) else None
        if (
            following is not None
            and rng.random() < LOOP_CHANCE
            and abs(branch.y - following.y) < LOOP_REACH
        ):
            edges.append((branch, following))  # a loop back into the spine
        elif rng.random() < TIP_CHANCE:
            tip = _free_spot(rng, branch, taken, labels, height)
            if tip is not None:
                taken.append(tip)
                stars.append(_star(rng, tip, joined=True, big=False))
                edges.append((branch, tip))

    for _ in range(max(40, height // 8)):
        spot = NodePosition(rng.uniform(4, MAP_WIDTH - 4), rng.uniform(4, height - 4))
        if all(math.dist((spot.x, spot.y), (p.x, p.y)) > BACKGROUND_CLEARANCE for p in positions):
            bright = rng.random() < BRIGHT_BACKGROUND_CHANCE
            stars.append(_star(rng, spot, joined=False, big=bright))

    nebulae = [
        Nebula(
            x=rng.uniform(-0.1, 1.1) * MAP_WIDTH,
            y=rng.uniform(0.05, 0.95) * height,
            width=rng.uniform(170, 300),
            height=rng.uniform(110, 210),
            colour=rng.choice(NEBULA_COLOURS),
            opacity=rng.uniform(0.35, 0.6),
            angle=rng.uniform(-40, 40),
        )
        for _ in range(max(3, height // 330))
    ]
    return Sky(stars=stars, lines=_segments(edges), nebulae=nebulae)


def _star(rng: random.Random, at: NodePosition, *, joined: bool, big: bool) -> SkyStar:
    if joined:
        size = rng.uniform(4, 6.5) if big else rng.uniform(3, 4.5)
    else:
        size = rng.uniform(2.6, 3.6) if big else rng.uniform(1, 2.4)
    return SkyStar(
        x=at.x,
        y=at.y,
        size=round(size, 1),
        colour=rng.choice(STAR_COLOURS),
        brightness=round(rng.uniform(0.75, 1) if joined else rng.uniform(0.3, 0.9), 2),
        twinkle_seconds=round(rng.uniform(2.5, 6.5), 1),
        delay_seconds=round(-rng.uniform(0, 6.5), 1),
        joined=joined,
    )


def _free_spot(
    rng: random.Random,
    near: NodePosition,
    taken: list[NodePosition],
    labels: list[tuple[NodePosition, bool]],
    height: int,
) -> NodePosition | None:
    """A point 55 to 85 px from `near`, inside the sky, clear of stars and of their labels."""
    for _ in range(12):
        angle = rng.uniform(0, math.tau)
        distance = rng.uniform(55, 85)
        spot = NodePosition(
            near.x + distance * math.cos(angle), near.y + distance * math.sin(angle)
        )
        inside = 0.06 * MAP_WIDTH < spot.x < 0.94 * MAP_WIDTH and EDGE < spot.y < height - EDGE
        clear = all(math.dist((spot.x, spot.y), (p.x, p.y)) > STAR_CLEARANCE for p in taken)
        unlabelled = not any(_under_label(spot, star, right) for star, right in labels)
        spine = [star for star, _ in labels]
        off_lines = all(_to_segment(spot, a, b) > EDGE for a, b in pairwise(spine))
        if inside and clear and unlabelled and off_lines:
            return spot
    return None


def _under_label(spot: NodePosition, star: NodePosition, right: bool) -> bool:
    dx = spot.x - star.x if right else star.x - spot.x
    return 0 < dx < LABEL_ROOM + EDGE and abs(spot.y - star.y) < 2 * EDGE


def _to_segment(p: NodePosition, a: NodePosition, b: NodePosition) -> float:
    dx, dy = b.x - a.x, b.y - a.y
    length = dx * dx + dy * dy
    t = 0.0 if not length else max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / length))
    return math.dist((p.x, p.y), (a.x + t * dx, a.y + t * dy))


def _segments(edges: Iterable[tuple[NodePosition, NodePosition]]) -> str:
    return " ".join(f"M {a.x:.1f} {a.y:.1f} L {b.x:.1f} {b.y:.1f}" for a, b in edges)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))
