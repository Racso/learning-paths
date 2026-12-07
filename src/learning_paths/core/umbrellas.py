"""Umbrella skills: whole fields rather than technologies (D14).

An umbrella is not worth a course of its own when the goal already names something
more specific inside it, so the gap drops it. When it stays (alone in the goal, or as
an ancestor of a target) it gets a short orientation instead of a full course.
"""

from collections.abc import Mapping, Sequence

from learning_paths.core.skill_graph import Skill, SkillGraph

UMBRELLAS: Mapping[str, frozenset[str]] = {
    "Mobile": frozenset({"iOS", "Android", "Kotlin", "Dart", "Flutter", "React Native"}),
    "DevOps": frozenset({"Docker", "AWS", "Linux", "GitHub Actions"}),
    "AI": frozenset(
        {"Machine Learning", "RAG", "Prompt Engineering", "Claude Code", "GitHub Copilot"}
    ),
    "Design": frozenset(),
}
"""Each umbrella with the skills it covers beyond its descendants in the taxonomy,
which is market data and leaves, say, iOS outside Mobile."""

ORIENTATION_MODULES = 2


def is_umbrella(skill: Skill) -> bool:
    return skill.name in UMBRELLAS


def covers(graph: SkillGraph, umbrella: Skill, skill: Skill) -> bool:
    return skill.name in UMBRELLAS.get(umbrella.name, frozenset()) or umbrella in graph.ancestors(
        skill.id
    )


def without_covered_umbrellas(graph: SkillGraph, target_ids: Sequence[int]) -> list[int]:
    """The targets, minus any umbrella that another target already falls under."""
    targets = [graph.get(t) for t in target_ids]
    return [
        t.id
        for t in targets
        if not (is_umbrella(t) and any(covers(graph, t, other) for other in targets if other != t))
    ]
