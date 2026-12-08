"""Provider adapters for the AI protocols of `learning_paths.core.ai` (D7).

`build_ai_services` reads the environment and wires whatever is configured. Nothing
outside this package imports a provider SDK.
"""

from enum import StrEnum

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from learning_paths.ai.claude import ClaudeBatch, ClaudeModel
from learning_paths.ai.gpt import GPTBatch, GPTModel, GPTTranscriber
from learning_paths.core.ai import AIServices, BatchModel, Capability, StructuredModel
from learning_paths.core.budget import DailyBudget, with_budget


class Provider(StrEnum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


class AISettings(BaseSettings):
    """Every variable is optional: without keys the app runs on bundled content (D12)."""

    model_config = SettingsConfigDict(env_prefix="LP_", env_file=".env", extra="ignore")

    anthropic_api_key: SecretStr | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
    openai_api_key: SecretStr | None = Field(default=None, validation_alias="OPENAI_API_KEY")

    generation_provider: Provider | None = None
    grading_provider: Provider | None = None
    disabled: set[Capability] = Field(default_factory=set)
    daily_ai_calls: int | None = Field(default=None, ge=0)
    """A cap on AI calls per UTC day, for a public instance (D18). Empty means no cap."""

    anthropic_generation_model: str = "claude-opus-5-5"
    anthropic_generation_effort: str | None = "low"
    """Opus at low effort wrote tighter modules than Sonnet at its default, at about the
    same cost and faster (D15). Empty means the model's own default."""
    anthropic_grading_model: str = "claude-haiku-5-5"
    openai_generation_model: str = "gpt-6.1-terra"
    openai_grading_model: str = "gpt-6-luna"
    openai_transcription_model: str = "gpt-transcribe"

    def available(self) -> list[Provider]:
        keys = {Provider.ANTHROPIC: self.anthropic_api_key, Provider.OPENAI: self.openai_api_key}
        return [provider for provider, key in keys.items() if key is not None]

    def pick(self, preferred: Provider | None) -> Provider | None:
        available = self.available()
        if preferred is not None:
            return preferred if preferred in available else None
        return available[0] if available else None


def build_ai_services(settings: AISettings | None = None) -> AIServices:
    settings = settings or AISettings()
    claude = (
        AsyncAnthropic(api_key=settings.anthropic_api_key.get_secret_value())
        if settings.anthropic_api_key
        else None
    )
    gpt = (
        AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value())
        if settings.openai_api_key
        else None
    )

    def structured(provider: Provider | None, *, grading: bool) -> StructuredModel | None:
        if provider is Provider.ANTHROPIC and claude:
            model = (
                settings.anthropic_grading_model if grading else settings.anthropic_generation_model
            )
            effort = None if grading else settings.anthropic_generation_effort or None
            return ClaudeModel(claude, model, effort=effort)
        if provider is Provider.OPENAI and gpt:
            model = settings.openai_grading_model if grading else settings.openai_generation_model
            return GPTModel(gpt, model)
        return None

    def batch(provider: Provider | None) -> BatchModel | None:
        if provider is Provider.ANTHROPIC and claude:
            return ClaudeBatch(
                claude,
                settings.anthropic_generation_model,
                effort=settings.anthropic_generation_effort or None,
            )
        if provider is Provider.OPENAI and gpt:
            return GPTBatch(gpt, settings.openai_generation_model)
        return None

    def unless_disabled[T](capability: Capability, service: T | None) -> T | None:
        return None if capability in settings.disabled else service

    generation = settings.pick(settings.generation_provider)
    grading = settings.pick(settings.grading_provider)
    transcriber = GPTTranscriber(gpt, settings.openai_transcription_model) if gpt else None
    services = AIServices(
        generator=unless_disabled(Capability.GENERATION, structured(generation, grading=False)),
        batch=unless_disabled(Capability.BATCH, batch(generation)),
        grader=unless_disabled(Capability.GRADING, structured(grading, grading=True)),
        transcriber=unless_disabled(Capability.TRANSCRIPTION, transcriber),
    )
    if settings.daily_ai_calls is None:
        return services
    return with_budget(services, DailyBudget(settings.daily_ai_calls))


__all__ = ["AISettings", "Provider", "build_ai_services"]
