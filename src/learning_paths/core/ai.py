"""What the core needs from an AI, independent of any provider (D7).

Adapters in `learning_paths.ai` implement these protocols. The core only sees the
protocols and the two exceptions, so a missing key or a failing provider is a value
it can reason about instead of an import or a crash.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel


class AIError(Exception):
    """An AI call failed. The message is safe to show to the learner."""


class AIUnavailableError(AIError):
    """The capability is not configured (no key, or disabled on purpose)."""


class Capability(StrEnum):
    GENERATION = "generation"
    BATCH = "batch"
    GRADING = "grading"
    TRANSCRIPTION = "transcription"


@dataclass(frozen=True, slots=True)
class Prompt:
    system: str
    user: str


class StructuredModel(Protocol):
    """Answers a prompt with an instance of the given model."""

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T: ...


class BatchModel(Protocol):
    """Submits many prompts at once, cheaper and slower than `StructuredModel`."""

    async def submit(self, prompts: Mapping[str, Prompt], schema: type[BaseModel]) -> str:
        """Return the provider's batch id."""
        ...

    async def collect[T: BaseModel](self, batch_id: str, schema: type[T]) -> dict[str, T] | None:
        """Results by prompt key, or None while the batch is still running.

        Prompts that failed inside a finished batch are left out of the result.
        """
        ...


class Transcriber(Protocol):
    async def transcribe(self, audio: bytes, filename: str) -> str: ...


@dataclass(frozen=True, slots=True)
class AIServices:
    """The AI capabilities this instance has. Any of them may be missing."""

    generator: StructuredModel | None = None
    batch: BatchModel | None = None
    grader: StructuredModel | None = None
    transcriber: Transcriber | None = None

    def capabilities(self) -> dict[Capability, bool]:
        return {
            Capability.GENERATION: self.generator is not None,
            Capability.BATCH: self.batch is not None,
            Capability.GRADING: self.grader is not None,
            Capability.TRANSCRIPTION: self.transcriber is not None,
        }

    def require_generator(self) -> StructuredModel:
        if self.generator is None:
            raise AIUnavailableError("Course generation is not configured on this server.")
        return self.generator

    def require_grader(self) -> StructuredModel:
        if self.grader is None:
            raise AIUnavailableError("The AI grader is not available right now.")
        return self.grader

    def require_transcriber(self) -> Transcriber:
        if self.transcriber is None:
            raise AIUnavailableError("Voice answers are not available on this server.")
        return self.transcriber
