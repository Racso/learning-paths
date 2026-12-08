"""A daily cap on AI calls, for an instance anyone can reach (D18).

The wrappers count calls before they reach the provider. Past the cap they raise
`AIUnavailableError`, so every flow takes the same fallback it takes when a provider fails.
The count lives in memory: a restart starts the day over, which is fine for a demo.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from pydantic import BaseModel

from learning_paths.core.ai import (
    AIServices,
    AIUnavailableError,
    BatchModel,
    Prompt,
    StructuredModel,
    Transcriber,
)


def _today() -> date:
    return datetime.now(UTC).date()


@dataclass(slots=True)
class DailyBudget:
    limit: int
    clock: Callable[[], date] = _today
    day: date | None = field(default=None, init=False)
    used: int = field(default=0, init=False)

    def spend(self, calls: int = 1) -> None:
        today = self.clock()
        if today != self.day:
            self.day, self.used = today, 0
        if self.used + calls > self.limit:
            raise AIUnavailableError("This server's AI budget for today is spent.")
        self.used += calls


@dataclass(frozen=True, slots=True)
class _Model:
    inner: StructuredModel
    budget: DailyBudget

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T:
        self.budget.spend()
        return await self.inner.complete(prompt, schema)


@dataclass(frozen=True, slots=True)
class _Batch:
    inner: BatchModel
    budget: DailyBudget

    async def submit(self, prompts: Mapping[str, Prompt], schema: type[BaseModel]) -> str:
        self.budget.spend(len(prompts))
        return await self.inner.submit(prompts, schema)

    async def collect[T: BaseModel](self, batch_id: str, schema: type[T]) -> dict[str, T] | None:
        return await self.inner.collect(batch_id, schema)


@dataclass(frozen=True, slots=True)
class _Transcriber:
    inner: Transcriber
    budget: DailyBudget

    async def transcribe(self, audio: bytes, filename: str) -> str:
        self.budget.spend()
        return await self.inner.transcribe(audio, filename)


def with_budget(services: AIServices, budget: DailyBudget) -> AIServices:
    """The same services, each call counted against one shared daily budget."""
    return AIServices(
        generator=_Model(services.generator, budget) if services.generator else None,
        batch=_Batch(services.batch, budget) if services.batch else None,
        grader=_Model(services.grader, budget) if services.grader else None,
        transcriber=_Transcriber(services.transcriber, budget) if services.transcriber else None,
    )
