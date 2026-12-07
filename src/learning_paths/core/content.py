"""The learning material an AI generates, as validated models.

The same classes describe the material to the providers (their JSON schema drives
structured output) and validate what comes back. Fields have no defaults on purpose:
strict structured output requires every property, so "absent" is spelled `None`.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class _Content(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Transfer(StrEnum):
    """How much of a concept the learner already brings from a skill they know."""

    NEW = "new"
    SIMILAR = "similar"
    SAME = "same"


class ModuleOutline(_Content):
    title: str
    summary: str = Field(description="One sentence on what the learner can do after it.")
    concepts: list[str] = Field(description="Concepts covered, in teaching order.")


class Syllabus(_Content):
    """The fixed teaching order of a skill (D4), before any module is written."""

    title: str
    summary: str
    modules: list[ModuleOutline]


class Card(_Content):
    title: str
    transfer: Transfer = Field(
        description="new: explain fully. similar: show it, then only the differences. "
        "same: one line saying it works like the known skill."
    )
    transfer_from: str | None = Field(
        description="The known skill this card builds on, or null when transfer is new."
    )
    body: str = Field(description="Markdown, short. Never re-explain what the learner knows.")
    code: str | None
    code_language: str | None
    minutes: int = Field(description="Estimated reading and trying time, 1 to 10.")


class ExerciseKind(StrEnum):
    EXPLAIN = "explain"
    FIND_BUG = "find_bug"


class Option(_Content):
    text: str
    correct: bool
    feedback: str = Field(description="Why this option is right or wrong, one sentence.")


class Exercise(_Content):
    kind: ExerciseKind
    prompt: str
    code: str
    code_language: str
    key_points: list[str] = Field(description="What a good open answer must mention.")
    options: list[Option] = Field(
        description="Fallback multiple choice: 3 or 4 options, exactly one correct."
    )

    @property
    def correct_option(self) -> Option:
        return next(option for option in self.options if option.correct)


class Module(_Content):
    title: str
    cards: list[Card]
    exercises: list[Exercise]

    @property
    def minutes(self) -> int:
        return sum(card.minutes for card in self.cards)


class Verdict(StrEnum):
    CORRECT = "correct"
    PARTIAL = "partial"
    INCORRECT = "incorrect"


class Grade(_Content):
    verdict: Verdict
    feedback: str = Field(description="Two or three sentences, addressed to the learner.")
    missed_points: list[str]
