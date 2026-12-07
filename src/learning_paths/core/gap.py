"""Gap analysis: which skills stand between a profile and its goal (D10).

Plain rules over the taxonomy, no AI: the gap is the goal's skills plus their
ancestors, minus what the learner already knows well enough, minus any umbrella field
a more specific target already covers (D14).
"""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from learning_paths.core.profile import Level, Profile
from learning_paths.core.skill_graph import Skill, SkillGraph
from learning_paths.core.umbrellas import without_covered_umbrellas

SUFFICIENT = Level.WORKING
"""Knowing a skill at this level or above takes it out of the gap."""


class Reason(StrEnum):
    TARGET = "target"
    PREREQUISITE = "prerequisite"


class GapStep(BaseModel):
    model_config = ConfigDict(frozen=True)

    skill: Skill
    reason: Reason
    current_level: Level | None
    related_known: tuple[Skill, ...]
    """Known skills next to this one in the taxonomy: what makes the course shorter (D4)."""


class GapAnalysis(BaseModel):
    model_config = ConfigDict(frozen=True)

    steps: tuple[GapStep, ...]
    already_known: tuple[Skill, ...]

    @property
    def skill_ids(self) -> list[int]:
        return [step.skill.id for step in self.steps]


def _related(graph: SkillGraph, skill: Skill) -> list[Skill]:
    neighbours = [*graph.ancestors(skill.id), *graph.children(skill.id)]
    if skill.parent_id is not None and skill.parent_id in graph:
        neighbours += [s for s in graph.children(skill.parent_id) if s.id != skill.id]
    return neighbours


def analyze_gap(graph: SkillGraph, profile: Profile) -> GapAnalysis:
    if profile.goal is None:
        return GapAnalysis(steps=(), already_known=())
    known = {k.skill_id for k in profile.known}
    steps: list[GapStep] = []
    already_known: list[Skill] = []
    seen: set[int] = set()
    for target_id in without_covered_umbrellas(graph, profile.goal.target_skill_ids):
        target = graph.get(target_id)
        for skill in [*reversed(graph.ancestors(target_id)), target]:
            if skill.id in seen:
                continue
            seen.add(skill.id)
            level = profile.level_of(skill.id)
            if level is not None and level.rank >= SUFFICIENT.rank:
                if skill.id == target_id:
                    already_known.append(skill)
                continue
            related = tuple(s for s in _related(graph, skill) if s.id in known)
            steps.append(
                GapStep(
                    skill=skill,
                    reason=Reason.TARGET if skill.id == target_id else Reason.PREREQUISITE,
                    current_level=level,
                    related_known=related,
                )
            )
    return GapAnalysis(steps=tuple(steps), already_known=tuple(already_known))


class PathDiff(BaseModel):
    """What a change of goal does to the path: completed work on kept skills survives."""

    model_config = ConfigDict(frozen=True)

    kept: tuple[int, ...]
    added: tuple[int, ...]
    dropped: tuple[int, ...]


def diff_paths(before: Sequence[int], after: Sequence[int]) -> PathDiff:
    return PathDiff(
        kept=tuple(s for s in after if s in before),
        added=tuple(s for s in after if s not in before),
        dropped=tuple(s for s in before if s not in after),
    )
