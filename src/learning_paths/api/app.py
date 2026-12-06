from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from learning_paths.core import Skill, SkillGraph, UnknownSkillError

app = FastAPI(title="Learning Paths")

_skill_graph = SkillGraph.bundled()


def get_skill_graph() -> SkillGraph:
    return _skill_graph


SkillGraphDep = Annotated[SkillGraph, Depends(get_skill_graph)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/skills/roots")
def list_root_skills(graph: SkillGraphDep) -> list[Skill]:
    return graph.roots()


@app.get("/skills/{skill_id}/children")
def list_child_skills(skill_id: int, graph: SkillGraphDep) -> list[Skill]:
    try:
        return graph.children(skill_id)
    except UnknownSkillError:
        raise HTTPException(status_code=404, detail=f"Unknown skill {skill_id}") from None
