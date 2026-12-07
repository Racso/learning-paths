"""Progress along a path: what is done, what is next, and when it ends (D5, D10)."""

import math
from collections.abc import Sequence
from datetime import date, timedelta

from pydantic import BaseModel, ConfigDict

ESTIMATED_MODULE_MINUTES = 20
"""A module not written yet is planned as one session (D5)."""


class ModulePlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    skill_id: int
    index: int
    title: str
    minutes: int
    ready: bool
    done: bool


class PathPlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    modules: tuple[ModulePlan, ...]

    @property
    def done(self) -> list[ModulePlan]:
        return [m for m in self.modules if m.done]

    @property
    def next(self) -> ModulePlan | None:
        return next((m for m in self.modules if not m.done), None)

    @property
    def remaining_minutes(self) -> int:
        return sum(m.minutes for m in self.modules if not m.done)

    @property
    def fraction_done(self) -> float:
        total = sum(m.minutes for m in self.modules)
        return 1.0 if total == 0 else 1 - self.remaining_minutes / total

    def finish_date(self, weekly_minutes: int, today: date) -> date:
        """When the path ends at the learner's pace. A missed day only moves this date."""
        days = math.ceil(self.remaining_minutes / (weekly_minutes / 7))
        return today + timedelta(days=days)


def upcoming(plan: PathPlan, count: int) -> Sequence[ModulePlan]:
    return [m for m in plan.modules if not m.done][:count]
