from datetime import date
from typing import Any

import pytest
from pydantic import BaseModel, SecretStr

from learning_paths.ai import AISettings, Provider, build_ai_services
from learning_paths.core.ai import AIServices, AIUnavailableError, Capability, Prompt
from learning_paths.core.authoring import (
    grade_answer,
    module_prompt,
    remaining_module_prompts,
    syllabus_prompt,
    write_syllabus,
)
from learning_paths.core.budget import DailyBudget, with_budget
from learning_paths.core.content import (
    Exercise,
    ExerciseKind,
    Grade,
    ModuleOutline,
    Option,
    Syllabus,
    Verdict,
)

SYLLABUS = Syllabus(
    title="Go",
    summary="Go for people who already program.",
    modules=[
        ModuleOutline(title=f"Module {n}", summary="", concepts=[f"concept {n}"]) for n in range(4)
    ],
)


class FakeModel:
    """A StructuredModel that records prompts and returns canned answers."""

    def __init__(self, answer: BaseModel) -> None:
        self.answer = answer
        self.prompts: list[Prompt] = []

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T:
        self.prompts.append(prompt)
        assert isinstance(self.answer, schema)
        return self.answer


def _settings(**values: Any) -> AISettings:
    return AISettings.model_validate({"anthropic_api_key": None, "openai_api_key": None, **values})


def test_no_keys_means_no_capabilities() -> None:
    services = build_ai_services(_settings())
    assert not any(services.capabilities().values())
    with pytest.raises(AIUnavailableError):
        services.require_grader()


def test_one_key_enables_what_its_provider_offers() -> None:
    services = build_ai_services(_settings(anthropic_api_key=SecretStr("test")))
    capabilities = services.capabilities()
    assert capabilities[Capability.GRADING]
    assert not capabilities[Capability.TRANSCRIPTION]


def test_capabilities_can_be_disabled_on_purpose() -> None:
    settings = _settings(openai_api_key=SecretStr("test"), disabled={Capability.GRADING})
    capabilities = build_ai_services(settings).capabilities()
    assert not capabilities[Capability.GRADING]
    assert capabilities[Capability.TRANSCRIPTION]


def test_preferred_provider_without_a_key_is_unavailable() -> None:
    settings = _settings(anthropic_api_key=SecretStr("test"))
    assert settings.pick(Provider.OPENAI) is None
    assert settings.pick(None) is Provider.ANTHROPIC


def test_prompts_carry_the_background_and_the_order() -> None:
    known = ["TypeScript (expert, 8 years)"]
    assert "TypeScript (expert, 8 years)" in syllabus_prompt("Golang", known).user
    prompt = module_prompt("Golang", SYLLABUS, 2, known).user
    assert 'Write module 3, "Module 2"' in prompt
    assert prompt.index("Module 0") < prompt.index("Module 3")


def test_batch_prompts_skip_the_module_written_live() -> None:
    assert list(remaining_module_prompts("Golang", SYLLABUS, [])) == ["1", "2", "3"]


async def test_write_syllabus_uses_the_author() -> None:
    author = FakeModel(SYLLABUS)
    assert await write_syllabus(author, "Golang", []) is SYLLABUS
    assert "Plan a course on Golang" in author.prompts[0].user


async def test_grading_sends_the_answer_and_the_key_points() -> None:
    exercise = Exercise(
        kind=ExerciseKind.EXPLAIN,
        prompt="What does it print?",
        code='fmt.Println("hi")',
        code_language="go",
        key_points=["prints hi"],
        options=[Option(text="hi", correct=True, feedback="Yes.")],
    )
    grade = Grade(verdict=Verdict.CORRECT, feedback="Right.", missed_points=[])
    grader = FakeModel(grade)
    services = AIServices(grader=grader)
    assert await grade_answer(services.require_grader(), exercise, "it prints hi") is grade
    assert "it prints hi" in grader.prompts[0].user
    assert "- prints hi" in grader.prompts[0].user


async def test_the_daily_budget_stops_calls_and_resets_the_next_day() -> None:
    days = iter([date(2026, 12, 8), date(2026, 12, 8), date(2026, 12, 9)])
    model = FakeModel(SYLLABUS)
    services = with_budget(AIServices(generator=model), DailyBudget(1, clock=lambda: next(days)))
    prompt = Prompt(system="s", user="u")
    await services.require_generator().complete(prompt, Syllabus)
    with pytest.raises(AIUnavailableError):
        await services.require_generator().complete(prompt, Syllabus)
    await services.require_generator().complete(prompt, Syllabus)
    assert len(model.prompts) == 2
