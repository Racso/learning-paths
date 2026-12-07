"""The demo learner and the course bundled with the app (D12).

`python -m learning_paths.demo start`, then `collect` until nothing is pending, then
`export`: writes the course with the configured AI (first module live, the rest in batch)
and saves it under `data/demo/`.
On startup, an empty database gets the demo learner with that bundled course, so the
app works end to end without any API key.
"""

import argparse
import asyncio
import json
from importlib import resources
from pathlib import Path

from pydantic import BaseModel

from learning_paths.ai import build_ai_services
from learning_paths.core.content import Module, Syllabus
from learning_paths.core.profile import Goal, GoalKind, KnownSkill, Level
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.learning import Learning
from learning_paths.store import Store, make_engine

DEMO_NAME = "Ada"
DEMO_KNOWN = {
    "TypeScript": (Level.EXPERT, 8),
    "JavaScript": (Level.EXPERT, 10),
    "Node.js": (Level.WORKING, 6),
    "SQL": (Level.WORKING, 6),
    "React.js": (Level.WORKING, 5),
}
DEMO_GOAL = ("Backend services in Python", ("FastAPI",))
BUNDLE = resources.files("learning_paths") / "data" / "demo"


class BundledCourse(BaseModel):
    skill: str
    syllabus: Syllabus
    modules: dict[int, Module]


def create_demo_learner(store: Store, graph: SkillGraph) -> int:
    user = store.create_user(DEMO_NAME)
    assert user.id is not None
    for name, (level, years) in DEMO_KNOWN.items():
        store.put_known(
            user.id, KnownSkill(skill_id=graph.named(name).id, level=level, years=years)
        )
    description, targets = DEMO_GOAL
    store.set_goal(
        user.id,
        Goal(
            kind=GoalKind.STACK,
            description=description,
            target_skill_ids=tuple(graph.named(t).id for t in targets),
        ),
    )
    return user.id


def install_bundle(store: Store, graph: SkillGraph) -> None:
    """Give an empty database the demo learner and the bundled course."""
    if store.users() or not BUNDLE.is_dir():
        return
    user_id = create_demo_learner(store, graph)
    for path in sorted(BUNDLE.iterdir(), key=lambda p: p.name):
        bundled = BundledCourse.model_validate_json(path.read_text())
        course = store.add_course(user_id, graph.named(bundled.skill).id, bundled.syllabus)
        for index, module in bundled.modules.items():
            store.put_module(course.id, index, module)


async def start(learning: Learning) -> None:
    """Create the demo learner and start the path: first module live, the rest in batch."""
    user_id = create_demo_learner(learning.store, learning.graph)
    await learning.start(user_id)
    print("Syllabi and the first module are written; the rest is in batch.")


async def collect(learning: Learning, *, fill: bool) -> bool:
    """Store finished batches; with `fill`, write what is still missing directly."""
    user_id = learning.store.users()[0].id
    assert user_id is not None
    print(f"{await learning.collect_batches(user_id)} modules arrived from batches.")
    if fill:
        for plan in learning.overview(user_id).plan.modules:
            if not plan.ready:
                await learning.module(user_id, plan.skill_id, plan.index)
                print(f"Wrote module {plan.index} of skill {plan.skill_id} directly.")
    pending = [m for m in learning.overview(user_id).plan.modules if not m.ready]
    print(f"{len(pending)} modules still pending.")
    return not pending


def export(learning: Learning, out_dir: Path) -> None:
    user_id = learning.store.users()[0].id
    assert user_id is not None
    out_dir.mkdir(parents=True, exist_ok=True)
    for order, course in enumerate(learning.store.courses(user_id).values()):
        bundled = BundledCourse(
            skill=learning.graph.get(course.skill_id).name,
            syllabus=course.syllabus,
            modules=course.modules,
        )
        path = out_dir / f"{order:02d}-{bundled.skill.lower().replace('.', '')}.json"
        path.write_text(json.dumps(bundled.model_dump(mode="json"), indent=1) + "\n")
        print(f"Wrote {path}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m learning_paths.demo")
    parser.add_argument("command", choices=["start", "collect", "export"])
    parser.add_argument("--db", default="sqlite:///demo-generation.db")
    parser.add_argument("--out", type=Path, default=Path("src/learning_paths/data/demo"))
    parser.add_argument("--fill", action="store_true", help="write missing modules directly")
    args = parser.parse_args()
    learning = Learning(SkillGraph.bundled(), Store(make_engine(args.db)), build_ai_services())
    match args.command:
        case "start":
            asyncio.run(start(learning))
        case "collect":
            asyncio.run(collect(learning, fill=args.fill))
        case "export":
            export(learning, args.out)


if __name__ == "__main__":
    main()
