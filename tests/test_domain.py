from datetime import date

import pytest
from pydantic import BaseModel

from learning_paths.core.ai import AIServices, AIUnavailableError, Prompt
from learning_paths.core.content import Card, Module, ModuleOutline, Syllabus, Transfer
from learning_paths.core.gap import Reason, analyze_gap, diff_paths
from learning_paths.core.profile import Goal, GoalKind, KnownSkill, Level, Profile
from learning_paths.core.progress import ModulePlan, PathPlan
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.learning import Learning
from learning_paths.store import Store, make_engine

GRAPH = SkillGraph.bundled()
JAVASCRIPT, TYPESCRIPT, ANGULAR, PYTHON, GOLANG = 7, 26, 181, 75, 52


def _profile(known: dict[int, Level], targets: tuple[int, ...]) -> Profile:
    return Profile(
        known=tuple(KnownSkill(skill_id=s, level=lvl, years=3) for s, lvl in known.items()),
        goal=Goal(kind=GoalKind.STACK, description="", target_skill_ids=targets),
    )


def test_gap_adds_missing_ancestors_before_the_target() -> None:
    gap = analyze_gap(GRAPH, _profile({}, (ANGULAR,)))
    assert [s.skill.name for s in gap.steps] == ["JavaScript", "TypeScript", "Angular"]
    assert [s.reason for s in gap.steps] == [
        Reason.PREREQUISITE,
        Reason.PREREQUISITE,
        Reason.TARGET,
    ]


def test_gap_skips_what_is_known_well_enough() -> None:
    gap = analyze_gap(
        GRAPH, _profile({JAVASCRIPT: Level.EXPERT, TYPESCRIPT: Level.BASIC}, (ANGULAR,))
    )
    assert [s.skill.name for s in gap.steps] == ["TypeScript", "Angular"]
    assert gap.steps[0].current_level is Level.BASIC
    assert [s.name for s in gap.steps[1].related_known] == ["TypeScript", "JavaScript"]


def test_known_target_is_reported_not_planned() -> None:
    gap = analyze_gap(GRAPH, _profile({PYTHON: Level.WORKING}, (PYTHON,)))
    assert gap.steps == ()
    assert [s.name for s in gap.already_known] == ["Python"]


def _gap_names(*targets: str) -> list[str]:
    ids = tuple(GRAPH.named(t).id for t in targets)
    return [s.skill.name for s in analyze_gap(GRAPH, _profile({}, ids)).steps]


def test_an_umbrella_covered_by_another_target_is_dropped() -> None:
    assert _gap_names("iOS", "Mobile") == ["iOS"]
    assert _gap_names("Mobile", "Firebase") == ["Mobile", "Firebase"]  # Mobile is its ancestor


def test_an_umbrella_alone_or_as_ancestor_stays() -> None:
    assert _gap_names("Mobile") == ["Mobile"]
    assert _gap_names("Kubernetes") == ["DevOps", "Kubernetes"]


def test_no_goal_no_gap() -> None:
    assert analyze_gap(GRAPH, Profile()).steps == ()


def test_diff_keeps_shared_skills() -> None:
    diff = diff_paths([1, 2, 3], [2, 3, 4])
    assert (diff.kept, diff.added, diff.dropped) == ((2, 3), (4,), (1,))


def test_plan_next_and_finish_date() -> None:
    plan = PathPlan(
        modules=tuple(
            ModulePlan(skill_id=1, index=i, title="", minutes=20, ready=True, done=i == 0)
            for i in range(3)
        )
    )
    assert plan.next is not None
    assert plan.next.index == 1
    assert plan.remaining_minutes == 40
    assert plan.finish_date(weekly_minutes=140, today=date(2026, 12, 7)) == date(2026, 12, 9)


SYLLABUS = Syllabus(
    title="Go",
    summary="",
    modules=[ModuleOutline(title=f"M{i}", summary="", concepts=["c"]) for i in range(3)],
)
MODULE = Module(
    title="M",
    cards=[
        Card(
            title="c",
            transfer=Transfer.NEW,
            transfer_from=None,
            body="b",
            code=None,
            code_language=None,
            minutes=7,
        )
    ],
    exercises=[],
)


class FakeAuthor:
    def __init__(self) -> None:
        self.calls = 0

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T:
        self.calls += 1
        answer = SYLLABUS if schema is Syllabus else MODULE
        assert isinstance(answer, schema)
        return answer


@pytest.fixture
def store() -> Store:
    return Store(make_engine("sqlite://"))


def _learner(store: Store, ai: AIServices) -> tuple[Learning, int]:
    learning = Learning(GRAPH, store, ai)
    user = store.create_user("Ada")
    assert user.id is not None
    store.put_known(user.id, KnownSkill(skill_id=TYPESCRIPT, level=Level.EXPERT, years=8))
    store.set_goal(user.id, Goal(kind=GoalKind.STACK, description="Go", target_skill_ids=(GOLANG,)))
    return learning, user.id


def test_store_round_trips_a_profile(store: Store) -> None:
    _, user_id = _learner(store, AIServices())
    profile = store.profile(user_id)
    assert profile.level_of(TYPESCRIPT) is Level.EXPERT
    assert profile.goal is not None
    assert profile.goal.target_skill_ids == (GOLANG,)
    store.remove_known(user_id, TYPESCRIPT)
    assert store.profile(user_id).known == ()


async def test_start_writes_syllabus_and_first_module_then_progress_moves(store: Store) -> None:
    author = FakeAuthor()
    learning, user_id = _learner(store, AIServices(generator=author))
    assert learning.overview(user_id).plan.modules[0].index == -1
    await learning.start(user_id)
    plan = learning.overview(user_id).plan
    assert [m.ready for m in plan.modules] == [True, False, False]
    assert plan.modules[0].minutes == 7
    learning.complete(user_id, GOLANG, 0)
    assert learning.overview(user_id).plan.next == plan.modules[1]


async def test_a_module_not_written_yet_is_written_on_demand(store: Store) -> None:
    author = FakeAuthor()
    learning, user_id = _learner(store, AIServices(generator=author))
    await learning.start(user_id)
    calls = author.calls
    assert await learning.module(user_id, GOLANG, 2) == MODULE
    assert await learning.module(user_id, GOLANG, 2) == MODULE
    assert author.calls == calls + 1


async def test_start_without_generation_fails_clearly(store: Store) -> None:
    learning, user_id = _learner(store, AIServices())
    with pytest.raises(AIUnavailableError, match="not configured"):
        await learning.start(user_id)
