"""The application service: the core rules, the store and the AI, put together.

The interfaces (HTTP API, web UI) call this and nothing below it.
"""

import asyncio
from dataclasses import dataclass

from learning_paths.core.ai import AIError, AIServices
from learning_paths.core.authoring import remaining_module_prompts, write_module, write_syllabus
from learning_paths.core.content import Module
from learning_paths.core.gap import GapAnalysis, analyze_gap
from learning_paths.core.progress import ESTIMATED_MODULE_MINUTES, ModulePlan, PathPlan
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.core.umbrellas import ORIENTATION_MODULES, is_umbrella
from learning_paths.store import Course, Store

UNPLANNED_MODULES = 5
"""How many sessions a skill without a syllabus yet is planned as."""


@dataclass(frozen=True, slots=True)
class Overview:
    gap: GapAnalysis
    plan: PathPlan
    courses: dict[int, Course]


class Learning:
    def __init__(self, graph: SkillGraph, store: Store, ai: AIServices) -> None:
        self.graph = graph
        self.store = store
        self.ai = ai

    def overview(self, user_id: int) -> Overview:
        profile = self.store.profile(user_id)
        gap = analyze_gap(self.graph, profile)
        courses = self.store.courses(user_id)
        modules: list[ModulePlan] = []
        for step in gap.steps:
            course = courses.get(step.skill.id)
            if course is None:
                modules.append(
                    ModulePlan(
                        skill_id=step.skill.id,
                        index=-1,
                        title=f"{step.skill.name}: not planned yet",
                        minutes=(
                            ORIENTATION_MODULES if is_umbrella(step.skill) else UNPLANNED_MODULES
                        )
                        * ESTIMATED_MODULE_MINUTES,
                        ready=False,
                        done=False,
                    )
                )
                continue
            for index, outline in enumerate(course.syllabus.modules):
                written = course.modules.get(index)
                modules.append(
                    ModulePlan(
                        skill_id=step.skill.id,
                        index=index,
                        title=outline.title,
                        minutes=written.minutes if written else ESTIMATED_MODULE_MINUTES,
                        ready=written is not None,
                        done=index in course.completed,
                    )
                )
        return Overview(gap=gap, plan=PathPlan(modules=tuple(modules)), courses=courses)

    async def start(self, user_id: int) -> None:
        """Plan every skill of the gap and write the first module now; batch the rest (D8)."""
        profile = self.store.profile(user_id)
        author = self.ai.require_generator()
        known = profile.background(self.graph)
        existing = self.store.courses(user_id)
        missing = [
            s.skill for s in analyze_gap(self.graph, profile).steps if s.skill.id not in existing
        ]
        syllabi = await asyncio.gather(
            *(
                write_syllabus(author, skill.name, known, orientation=is_umbrella(skill))
                for skill in missing
            )
        )
        new_courses = [
            self.store.add_course(user_id, skill.id, syllabus)
            for skill, syllabus in zip(missing, syllabi, strict=True)
        ]
        overview = self.overview(user_id)
        upcoming = overview.plan.next
        if upcoming is not None and not upcoming.ready:
            await self.module(user_id, upcoming.skill_id, upcoming.index)
        if self.ai.batch is None:
            return
        for course in new_courses:
            skill = self.graph.get(course.skill_id)
            prompts = {
                key: prompt
                for key, prompt in remaining_module_prompts(
                    skill.name, course.syllabus, known, first=0
                ).items()
                if int(key) not in self.store.courses(user_id)[course.skill_id].modules
            }
            if prompts:
                batch_id = await self.ai.batch.submit(prompts, Module)
                self.store.set_batch(course.id, batch_id)

    async def collect_batches(self, user_id: int) -> int:
        """Store whatever finished batches produced. Returns how many modules arrived."""
        if self.ai.batch is None:
            return 0
        arrived = 0
        for course in self.store.courses(user_id).values():
            if course.batch_id is None:
                continue
            try:
                results = await self.ai.batch.collect(course.batch_id, Module)
            except AIError:
                continue
            if results is None:
                continue
            for key, module in results.items():
                if int(key) not in course.modules:
                    self.store.put_module(course.id, int(key), module)
                    arrived += 1
            self.store.set_batch(course.id, None)
        return arrived

    async def module(self, user_id: int, skill_id: int, index: int) -> Module:
        """A module's content: stored, from a finished batch, or written now as a fallback."""
        course = self._course(user_id, skill_id)
        if index in course.modules:
            return course.modules[index]
        await self.collect_batches(user_id)
        course = self._course(user_id, skill_id)
        if index in course.modules:
            return course.modules[index]
        profile = self.store.profile(user_id)
        module = await write_module(
            self.ai.require_generator(),
            self.graph.get(skill_id).name,
            course.syllabus,
            index,
            profile.background(self.graph),
        )
        self.store.put_module(course.id, index, module)
        return module

    def complete(self, user_id: int, skill_id: int, index: int) -> None:
        self.store.complete(self._course(user_id, skill_id).id, index)

    def _course(self, user_id: int, skill_id: int) -> Course:
        course = self.store.course(user_id, skill_id)
        if course is None:
            raise LookupError(f"No course for skill {skill_id}")
        return course
