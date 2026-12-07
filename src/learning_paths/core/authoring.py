"""Prompts and calls that turn a learner's background into course material (D4, D5, D8)."""

from collections.abc import Iterable, Sequence

from learning_paths.core.ai import Prompt, StructuredModel
from learning_paths.core.content import Exercise, Grade, Module, Syllabus

_AUTHOR_SYSTEM = """\
You write courses for people who already have professional skills and are learning a new one.

Rules:
- The order of topics is the canonical order for the new skill: basics first, then what
  builds on them. Never reorder or skip a topic because the learner knows something similar.
- What the learner already knows changes the depth, not the order. A concept that works the
  same as in a skill they know gets one line saying so. A similar one gets an example and
  only the differences. A new one gets a proper explanation.
- Be concrete and brief. Prefer one good code example to a paragraph.
- Write in English. Use Markdown in prose fields.
"""


def _background(known: Iterable[str]) -> str:
    lines = [f"- {skill}" for skill in known]
    return "\n".join(lines) if lines else "- nothing relevant declared"


def syllabus_prompt(skill: str, known: Sequence[str], *, orientation: bool = False) -> Prompt:
    if orientation:
        task = f"""\
{skill} is a whole field, not one technology. Plan a short orientation to it, not a
course: what the field covers, its main platforms or tools and how they differ, and
which one this learner should pick next given their background."""
        size = "1 to 2 modules"
    else:
        task = f"Plan a course on {skill}."
        size = "4 to 8 modules in teaching order"
    return Prompt(
        system=_AUTHOR_SYSTEM,
        user=f"""\
{task}

The learner already knows:
{_background(known)}

Return the syllabus: {size}, each about 20 minutes of work, with the concepts each
module covers.""",
    )


def module_prompt(skill: str, syllabus: Syllabus, index: int, known: Sequence[str]) -> Prompt:
    outline = "\n".join(
        f"{number}. {module.title}: {', '.join(module.concepts)}"
        for number, module in enumerate(syllabus.modules, start=1)
    )
    target = syllabus.modules[index]
    return Prompt(
        system=_AUTHOR_SYSTEM,
        user=f"""\
Course: {syllabus.title} ({skill}).

The learner already knows:
{_background(known)}

Syllabus:
{outline}

Write module {index + 1}, "{target.title}", covering: {", ".join(target.concepts)}.

- One card per concept, in that order. Mark each with how much the learner can transfer
  from what they know, and from which skill.
- Then two exercises: one asking what a short snippet does ("explain"), one asking where
  the bug is in a short snippet ("find_bug"). Snippets under 15 lines.
- Each exercise also carries 3 or 4 multiple-choice options with exactly one correct,
  used when the open answer cannot be graded.""",
    )


def remaining_module_prompts(
    skill: str, syllabus: Syllabus, known: Sequence[str], *, first: int = 1
) -> dict[str, Prompt]:
    """Prompts for the modules generated in batch, keyed by module index."""
    return {
        str(index): module_prompt(skill, syllabus, index, known)
        for index in range(first, len(syllabus.modules))
    }


_GRADER_SYSTEM = """\
You grade a learner's open answer to a programming exercise. Be fair and encouraging, but
do not accept vague answers. The answer may be a voice transcription: ignore filler words
and transcription errors. Write the feedback to the learner, in English, in plain text.

Verdicts:
- correct: the result is right and the reasoning holds, even if it is short or skips
  minor points.
- partial: the result is right but a key point is missing, or the reasoning is on the
  right track but incomplete.
- incorrect: the result is wrong, the reasoning behind a right result is wrong, or the
  answer does not address the exercise.
"""


def grading_prompt(exercise: Exercise, answer: str) -> Prompt:
    points = "\n".join(f"- {point}" for point in exercise.key_points)
    return Prompt(
        system=_GRADER_SYSTEM,
        user=f"""\
Exercise ({exercise.kind}): {exercise.prompt}

```{exercise.code_language}
{exercise.code}
```

A good answer mentions:
{points}

The learner answered:
<answer>
{answer}
</answer>""",
    )


async def write_syllabus(
    author: StructuredModel, skill: str, known: Sequence[str], *, orientation: bool = False
) -> Syllabus:
    return await author.complete(syllabus_prompt(skill, known, orientation=orientation), Syllabus)


async def write_module(
    author: StructuredModel, skill: str, syllabus: Syllabus, index: int, known: Sequence[str]
) -> Module:
    return await author.complete(module_prompt(skill, syllabus, index, known), Module)


async def grade_answer(grader: StructuredModel, exercise: Exercise, answer: str) -> Grade:
    return await grader.complete(grading_prompt(exercise, answer), Grade)
