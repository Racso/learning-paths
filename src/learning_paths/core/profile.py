"""What a learner knows and where they want to go (D9)."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from learning_paths.core.skill_graph import SkillGraph


class Level(StrEnum):
    BASIC = "basic"
    WORKING = "working"
    EXPERT = "expert"

    @property
    def rank(self) -> int:
        return list(Level).index(self)


class KnownSkill(BaseModel):
    model_config = ConfigDict(frozen=True)

    skill_id: int
    level: Level
    years: float = Field(ge=0, le=60)


class GoalKind(StrEnum):
    ROLE = "role"
    PROJECT = "project"
    STACK = "stack"


class Goal(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: GoalKind
    description: str
    target_skill_ids: tuple[int, ...]


class Profile(BaseModel):
    model_config = ConfigDict(frozen=True)

    known: tuple[KnownSkill, ...] = ()
    goal: Goal | None = None
    weekly_minutes: int = Field(default=140, ge=20, le=40 * 60)

    def level_of(self, skill_id: int) -> Level | None:
        return next((k.level for k in self.known if k.skill_id == skill_id), None)

    def background(self, graph: SkillGraph) -> list[str]:
        """The known skills as one line each, the way prompts and the UI show them."""
        return [
            f"{graph.get(k.skill_id).name} ({k.level}, {k.years:g} years)"
            for k in sorted(self.known, key=lambda k: (-k.level.rank, -k.years))
        ]
