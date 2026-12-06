"""Jinja + HTMX candidate for the UI spike: server-rendered fragments, no JavaScript of our own."""

from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from spikes.shared.map_layout import MAP_WIDTH, map_height, node_positions, trail_path
from spikes.shared.mock_data import (
    MAX_SKILL_LEVEL,
    PATH,
    PLAYER,
    PathStep,
    StepStatus,
    complete_current_step,
)

HERE = Path(__file__).parent
SHARED = HERE.parent / "shared"

INITIAL_PLAYER = PLAYER.model_copy(deep=True)
INITIAL_PATH = PATH.model_copy(deep=True)

templates = Jinja2Templates(directory=HERE / "templates")


def format_minutes(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if hours else f"{rest} min"


templates.env.filters["duration"] = format_minutes
templates.env.globals["MAX_SKILL_LEVEL"] = MAX_SKILL_LEVEL


@dataclass(frozen=True)
class MapNode:
    step: PathStep
    left_percent: float
    top: float
    starts_chapter: bool


@dataclass(frozen=True)
class MapView:
    height: int
    width: int
    trail: str
    lit_trail: str
    nodes: list[MapNode]


@dataclass(frozen=True)
class Reward:
    xp: int
    leveled_up: bool


def build_map() -> MapView:
    steps = PATH.steps
    positions = node_positions(len(steps))
    lit_count = sum(1 for step in steps if step.status is not StepStatus.LOCKED)
    nodes = [
        MapNode(
            step=step,
            left_percent=position.x / MAP_WIDTH * 100,
            top=position.y,
            starts_chapter=index == 0 or steps[index - 1].chapter != step.chapter,
        )
        for index, (step, position) in enumerate(zip(steps, positions, strict=True))
    ]
    return MapView(
        height=map_height(len(steps)),
        width=MAP_WIDTH,
        trail=trail_path(positions),
        lit_trail=trail_path(positions[:lit_count]),
        nodes=nodes,
    )


def page_context() -> dict[str, object]:
    return {
        "player": PLAYER,
        "path": PATH,
        "map": build_map(),
        "step": PATH.current_step,
        "reward": None,
    }


def award_xp(step: PathStep) -> Reward:
    PLAYER.xp += step.xp
    leveled_up = PLAYER.xp >= PLAYER.xp_to_next_level
    if leveled_up:
        PLAYER.xp -= PLAYER.xp_to_next_level
        PLAYER.level += 1
    return Reward(xp=step.xp, leveled_up=leveled_up)


def reset_state() -> None:
    for model, initial in ((PLAYER, INITIAL_PLAYER), (PATH, INITIAL_PATH)):
        snapshot = initial.model_copy(deep=True)
        for field_name in type(model).model_fields:
            setattr(model, field_name, getattr(snapshot, field_name))


app = FastAPI(title="Learning paths: Jinja + HTMX spike")
app.mount("/shared", StaticFiles(directory=SHARED), name="shared")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html", page_context())


@app.get("/steps/{step_id}", response_class=HTMLResponse)
def show_step(request: Request, step_id: int) -> HTMLResponse:
    step = next((step for step in PATH.steps if step.id == step_id), None)
    if step is None or step.status is StepStatus.LOCKED:
        raise HTTPException(status_code=404)
    return templates.TemplateResponse(
        request, "fragments/step_response.html", {"step": step, "reward": None}
    )


@app.post("/complete", response_class=HTMLResponse)
def complete(request: Request) -> HTMLResponse:
    completed = complete_current_step(PATH)
    reward = award_xp(completed) if completed else None
    context = page_context() | {"reward": reward}
    return templates.TemplateResponse(request, "fragments/complete_response.html", context)


@app.post("/reset")
def reset() -> Response:
    reset_state()
    return Response(status_code=204, headers={"HX-Refresh": "true"})
