"""AI shortcuts for filling in a profile (D9): goal to skills, CV to skills.

The AI only proposes names from the taxonomy; anything else it says is dropped,
and the learner confirms before anything is saved.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from learning_paths.core.ai import Prompt, StructuredModel
from learning_paths.core.profile import GoalKind, KnownSkill, Level
from learning_paths.core.skill_graph import Skill, SkillGraph, UnknownSkillError


class _Answer(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class GoalProposal(_Answer):
    kind: GoalKind
    title: str = Field(description="The goal in a few words, e.g. 'Backend developer in Go'.")
    skills: list[str] = Field(description="Skill names, exactly as written in the list given.")


class ProposedSkill(_Answer):
    name: str = Field(description="Exactly as written in the list given.")
    level: Level
    years: float


class CVProposal(_Answer):
    skills: list[ProposedSkill]


_SYSTEM = """\
You map free text about a person's career onto a fixed list of skills. Use only names from
the list, written exactly as given. Leave out what the list does not contain.
"""


def _catalogue(graph: SkillGraph) -> str:
    return ", ".join(sorted((s.name for s in graph), key=str.lower))


def goal_prompt(graph: SkillGraph, text: str) -> Prompt:
    return Prompt(
        system=_SYSTEM,
        user=f"""\
Skills: {_catalogue(graph)}

The learner wants to reach this goal:
<goal>
{text}
</goal>

Classify it (a role, a project, or a stack) and list the 1 to 5 skills it needs most,
most specific first. Do not add general prerequisites; they are added later. Do not add a
whole field (such as Mobile, DevOps or AI) when a more specific skill in the list covers it.""",
    )


def cv_prompt(graph: SkillGraph, cv: str) -> Prompt:
    return Prompt(
        system=_SYSTEM,
        user=f"""\
Skills: {_catalogue(graph)}

Read this CV and list the skills it shows, with a level (basic, working, expert) and the
years of use you can infer (0 when unclear):
<cv>
{cv}
</cv>""",
    )


def resolve(graph: SkillGraph, names: Sequence[str]) -> list[Skill]:
    """The proposed names that exist in the taxonomy, in order, without repeats."""
    skills: list[Skill] = []
    for name in names:
        try:
            skill = graph.named(name)
        except UnknownSkillError:
            continue
        if skill not in skills:
            skills.append(skill)
    return skills


async def propose_goal(model: StructuredModel, graph: SkillGraph, text: str) -> GoalProposal:
    proposal = await model.complete(goal_prompt(graph, text), GoalProposal)
    names = [s.name for s in resolve(graph, proposal.skills)]
    return proposal.model_copy(update={"skills": names})


async def read_cv(model: StructuredModel, graph: SkillGraph, cv: str) -> list[KnownSkill]:
    proposal = await model.complete(cv_prompt(graph, cv), CVProposal)
    found: dict[int, KnownSkill] = {}
    for proposed in proposal.skills:
        for skill in resolve(graph, [proposed.name]):
            years = min(max(proposed.years, 0), 60)
            found.setdefault(
                skill.id, KnownSkill(skill_id=skill.id, level=proposed.level, years=years)
            )
    return list(found.values())
