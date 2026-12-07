"""The JSON API: the taxonomy, a learner's gap and path, and the AI capabilities."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile

from learning_paths.core import Skill, SkillGraph, UnknownSkillError
from learning_paths.core.ai import AIError, Capability
from learning_paths.core.gap import GapAnalysis
from learning_paths.core.progress import PathPlan
from learning_paths.learning import Learning, Overview

router = APIRouter(prefix="/api")


def get_learning(request: Request) -> Learning:
    learning: Learning = request.app.state.learning
    return learning


LearningDep = Annotated[Learning, Depends(get_learning)]


def get_skill_graph(learning: LearningDep) -> SkillGraph:
    return learning.graph


SkillGraphDep = Annotated[SkillGraph, Depends(get_skill_graph)]


def get_overview(user_id: int, learning: LearningDep) -> Overview:
    if learning.store.user(user_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown user {user_id}")
    return learning.overview(user_id)


OverviewDep = Annotated[Overview, Depends(get_overview)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/capabilities")
def capabilities(learning: LearningDep) -> dict[Capability, bool]:
    return learning.ai.capabilities()


@router.get("/skills/roots")
def list_root_skills(graph: SkillGraphDep) -> list[Skill]:
    return graph.roots()


@router.get("/skills/{skill_id}/children")
def list_child_skills(skill_id: int, graph: SkillGraphDep) -> list[Skill]:
    try:
        return graph.children(skill_id)
    except UnknownSkillError:
        raise HTTPException(status_code=404, detail=f"Unknown skill {skill_id}") from None


@router.get("/users/{user_id}/gap")
def gap(overview: OverviewDep) -> GapAnalysis:
    return overview.gap


@router.get("/users/{user_id}/path")
def path(overview: OverviewDep) -> PathPlan:
    return overview.plan


@router.post("/transcribe")
async def transcribe(audio: UploadFile, learning: LearningDep) -> dict[str, str]:
    """Voice answer to text. Fails with 503 and a readable message, never with a crash."""
    try:
        transcriber = learning.ai.require_transcriber()
        text = await transcriber.transcribe(await audio.read(), audio.filename or "answer.webm")
    except AIError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {"text": text}
