"""Pages and HTMX fragments. Every AI failure renders a notice and a way forward (D6)."""

from dataclasses import dataclass
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from learning_paths.api.routes import LearningDep
from learning_paths.core.ai import AIError, Capability
from learning_paths.core.assist import propose_goal, read_cv
from learning_paths.core.authoring import grade_answer
from learning_paths.core.content import Exercise, Module
from learning_paths.core.gap import diff_paths
from learning_paths.core.profile import Goal, GoalKind, KnownSkill, Level
from learning_paths.core.progress import ModulePlan, PathPlan
from learning_paths.core.theming import BUNDLED, ThemeChoice
from learning_paths.learning import Learning
from learning_paths.store import User
from learning_paths.web import STATIC_DIR, templates
from learning_paths.web.map_layout import MAP_WIDTH, map_height, node_positions, trail_path

USER_COOKIE = "lp_user"

router = APIRouter(include_in_schema=False)


class NoUserError(Exception):
    """The request has no known learner; the app answers with a redirect to /welcome."""


def require_user(request: Request, learning: LearningDep) -> User:
    raw = request.cookies.get(USER_COOKIE, "")
    user = learning.store.user(int(raw)) if raw.isdigit() else None
    if user is None:
        raise NoUserError
    return user


UserDep = Annotated[User, Depends(require_user)]


def _uid(user: User) -> int:
    assert user.id is not None
    return user.id


def render(request: Request, name: str, **context: Any) -> HTMLResponse:
    return templates.TemplateResponse(request, name, context)


def notice(request: Request, message: str, **context: Any) -> HTMLResponse:
    return render(request, "fragments/notice.html", message=message, **context)


def redirect(url: str, request: Request) -> Response:
    """A redirect that also works for HTMX requests, which would otherwise swap the target."""
    if request.headers.get("HX-Request"):
        return Response(status_code=204, headers={"HX-Redirect": url})
    return RedirectResponse(url, status_code=303)


# Welcome: pick or create a learner


@router.get("/welcome")
def welcome(request: Request, learning: LearningDep) -> HTMLResponse:
    return render(request, "welcome.html", users=learning.store.users(), tab=None)


@router.post("/welcome")
def create_learner(
    name: Annotated[str, Form(min_length=1, max_length=40)], learning: LearningDep
) -> Response:
    user = learning.store.create_user(name.strip())
    response = RedirectResponse("/me", status_code=303)
    response.set_cookie(USER_COOKIE, str(user.id), httponly=True, samesite="lax")
    return response


@router.post("/welcome/{user_id}")
def choose_learner(user_id: int, learning: LearningDep) -> Response:
    if learning.store.user(user_id) is None:
        raise HTTPException(status_code=404)
    response = RedirectResponse("/path", status_code=303)
    response.set_cookie(USER_COOKIE, str(user_id), httponly=True, samesite="lax")
    return response


@router.get("/")
def home() -> Response:
    return RedirectResponse("/path", status_code=303)


# The Path


@dataclass(frozen=True, slots=True)
class Star:
    module: ModulePlan
    state: str
    left_percent: float
    top: float
    chapter: str | None


@dataclass(frozen=True, slots=True)
class Constellation:
    height: int
    width: int
    trail: str
    lit_trail: str
    stars: list[Star]


def _constellation(learning: Learning, plan: PathPlan) -> Constellation:
    modules = list(plan.modules)
    positions = node_positions(len(modules))
    current = plan.next
    stars: list[Star] = []
    for index, (module, position) in enumerate(zip(modules, positions, strict=True)):
        state = "done" if module.done else "current" if module == current else "locked"
        new_skill = index == 0 or modules[index - 1].skill_id != module.skill_id
        stars.append(
            Star(
                module=module,
                state=state,
                left_percent=position.x / MAP_WIDTH * 100,
                top=position.y,
                chapter=learning.graph.get(module.skill_id).name if new_skill else None,
            )
        )
    lit = len(plan.done) + (1 if current else 0)
    return Constellation(
        height=map_height(len(modules)),
        width=MAP_WIDTH,
        trail=trail_path(positions),
        lit_trail=trail_path(positions[:lit]),
        stars=stars,
    )


def _ids(raw: str | None) -> list[int]:
    return [int(part) for part in (raw or "").split(",") if part.isdigit()]


@router.get("/path")
async def the_path(
    request: Request,
    user: UserDep,
    learning: LearningDep,
    kept: str | None = None,
    added: str | None = None,
    dropped: str | None = None,
) -> HTMLResponse:
    user_id = _uid(user)
    await learning.collect_batches(user_id)
    overview = learning.overview(user_id)
    profile = learning.store.profile(user_id)
    diff = None
    if kept is not None or added is not None or dropped is not None:
        diff = {
            "kept": [learning.graph.get(i) for i in _ids(kept)],
            "added": [learning.graph.get(i) for i in _ids(added)],
            "dropped": [learning.graph.get(i) for i in _ids(dropped)],
        }
    return render(
        request,
        "path.html",
        tab="path",
        user=user,
        profile=profile,
        goal_skills=[learning.graph.get(i) for i in profile.goal.target_skill_ids]
        if profile.goal
        else [],
        overview=overview,
        sky=_constellation(learning, overview.plan),
        unplanned=any(m.index < 0 for m in overview.plan.modules),
        finish=overview.plan.finish_date(profile.weekly_minutes, date.today()),
        diff=diff,
        can_generate=learning.ai.generator is not None,
    )


@router.post("/path/start")
async def start_path(request: Request, user: UserDep, learning: LearningDep) -> Response:
    try:
        await learning.start(_uid(user))
    except AIError as error:
        return notice(request, f"The course could not be written: {error}", retry="/path/start")
    return redirect("/path", request)


@router.get("/path/star/{skill_id}/{index}")
def star_detail(
    request: Request, skill_id: int, index: int, user: UserDep, learning: LearningDep
) -> HTMLResponse:
    plan = learning.overview(_uid(user)).plan
    module = next((m for m in plan.modules if (m.skill_id, m.index) == (skill_id, index)), None)
    if module is None:
        raise HTTPException(status_code=404)
    course = learning.store.course(_uid(user), skill_id)
    outline = course.syllabus.modules[index] if course and index >= 0 else None
    return render(
        request,
        "fragments/star.html",
        module=module,
        outline=outline,
        skill=learning.graph.get(skill_id),
        is_next=module == plan.next,
    )


# Learn


@dataclass(frozen=True, slots=True)
class Lesson:
    skill_id: int
    index: int
    title: str
    skill: str

    @property
    def url(self) -> str:
        return f"/learn/{self.skill_id}/{self.index}"


@router.get("/learn")
def learn(
    request: Request,
    user: UserDep,
    learning: LearningDep,
    skill: int | None = None,
    index: int | None = None,
) -> HTMLResponse:
    plan = learning.overview(_uid(user)).plan
    if skill is not None and index is not None:
        target = next((m for m in plan.modules if (m.skill_id, m.index) == (skill, index)), None)
    else:
        target = plan.next
    lesson = None
    if target is not None and target.index >= 0:
        lesson = Lesson(
            skill_id=target.skill_id,
            index=target.index,
            title=target.title,
            skill=learning.graph.get(target.skill_id).name,
        )
    return render(
        request,
        "learn.html",
        tab="learn",
        lesson=lesson,
        unplanned=target is not None and target.index < 0,
        finished=bool(plan.modules) and plan.next is None,
        transcription=learning.ai.transcriber is not None,
    )


async def _module(learning: Learning, user: User, skill_id: int, index: int) -> Module:
    try:
        return await learning.module(_uid(user), skill_id, index)
    except LookupError:
        raise HTTPException(status_code=404) from None


def _exercise(module: Module, number: int) -> Exercise:
    if not 0 <= number < len(module.exercises):
        raise HTTPException(status_code=404)
    return module.exercises[number]


@router.get("/learn/{skill_id}/{index}/step/{step}")
async def lesson_step(
    request: Request, skill_id: int, index: int, step: int, user: UserDep, learning: LearningDep
) -> HTMLResponse:
    base = f"/learn/{skill_id}/{index}"
    try:
        module = await _module(learning, user, skill_id, index)
    except AIError as error:
        return notice(
            request,
            f"This module is not written yet and could not be written now: {error}",
            retry=f"{base}/step/{step}",
            retry_get=True,
        )
    total = len(module.cards) + len(module.exercises)
    context: dict[str, Any] = {
        "base": base,
        "step": step,
        "total": total,
        "module": module,
        "transcription": learning.ai.transcriber is not None,
        "grading": learning.ai.grader is not None,
    }
    if step < len(module.cards):
        return render(request, "fragments/card.html", card=module.cards[step], **context)
    if step < total:
        number = step - len(module.cards)
        return render(
            request,
            "fragments/exercise.html",
            exercise=_exercise(module, number),
            number=number,
            **context,
        )
    return render(request, "fragments/finish.html", **context)


@router.post("/learn/{skill_id}/{index}/exercise/{number}/answer")
async def answer(
    request: Request,
    skill_id: int,
    index: int,
    number: int,
    answer: Annotated[str, Form(max_length=4000)],
    user: UserDep,
    learning: LearningDep,
) -> HTMLResponse:
    module = await _module(learning, user, skill_id, index)
    exercise = _exercise(module, number)
    context = {"exercise": exercise, "base": f"/learn/{skill_id}/{index}", "number": number}
    if not answer.strip():
        return notice(request, "Write or record an answer first.")
    try:
        grade = await grade_answer(learning.ai.require_grader(), exercise, answer)
    except AIError as error:
        return render(request, "fragments/options.html", reason=str(error), **context)
    return render(request, "fragments/grade.html", grade=grade, **context)


@router.get("/learn/{skill_id}/{index}/exercise/{number}/options")
async def options(
    request: Request, skill_id: int, index: int, number: int, user: UserDep, learning: LearningDep
) -> HTMLResponse:
    module = await _module(learning, user, skill_id, index)
    return render(
        request,
        "fragments/options.html",
        exercise=_exercise(module, number),
        base=f"/learn/{skill_id}/{index}",
        number=number,
        reason=None,
    )


@router.post("/learn/{skill_id}/{index}/exercise/{number}/choose")
async def choose(
    request: Request,
    skill_id: int,
    index: int,
    number: int,
    option: Annotated[int, Form()],
    user: UserDep,
    learning: LearningDep,
) -> HTMLResponse:
    module = await _module(learning, user, skill_id, index)
    exercise = _exercise(module, number)
    if not 0 <= option < len(exercise.options):
        raise HTTPException(status_code=422)
    return render(
        request,
        "fragments/chosen.html",
        exercise=exercise,
        chosen=exercise.options[option],
    )


@router.post("/learn/{skill_id}/{index}/complete")
def complete(
    request: Request, skill_id: int, index: int, user: UserDep, learning: LearningDep
) -> HTMLResponse:
    learning.complete(_uid(user), skill_id, index)
    plan = learning.overview(_uid(user)).plan
    return render(request, "fragments/reward.html", next=plan.next, plan=plan)


# Me: what I know, where I am going


def _known_rows(learning: Learning, user: User) -> list[tuple[KnownSkill, str]]:
    profile = learning.store.profile(_uid(user))
    return [
        (known, learning.graph.get(known.skill_id).name)
        for known in sorted(profile.known, key=lambda k: (-k.level.rank, -k.years))
    ]


@router.get("/me")
def me(request: Request, user: UserDep, learning: LearningDep) -> HTMLResponse:
    profile = learning.store.profile(_uid(user))
    return render(
        request,
        "me.html",
        tab="me",
        user=user,
        profile=profile,
        known=_known_rows(learning, user),
        goal_skills=[learning.graph.get(i) for i in profile.goal.target_skill_ids]
        if profile.goal
        else [],
        capabilities=learning.ai.capabilities(),
        Capability=Capability,
        theme_choice=learning.store.theme_choice(_uid(user)),
        theme_choices=list(ThemeChoice),
        skill_theme=_skill_theme(learning, _uid(user)),
    )


def _skill_theme(learning: Learning, user_id: int) -> tuple[str, Any] | None:
    skill_id = learning.theme_skill(user_id)
    if skill_id is None:
        return None
    return learning.graph.get(skill_id).name, learning.skill_theme(skill_id)


# Theme (D16)


@router.get("/theme.css")
def theme_css(request: Request, learning: LearningDep) -> Response:
    """The chosen theme, loaded after the default stylesheet; empty for astronomy."""
    raw = request.cookies.get(USER_COOKIE, "")
    user = learning.store.user(int(raw)) if raw.isdigit() else None
    css = ""
    if user is not None:
        choice = learning.store.theme_choice(_uid(user))
        if choice in BUNDLED:
            css = (STATIC_DIR / "themes" / f"{choice.value}.css").read_text()
        elif choice is ThemeChoice.SKILL:
            skill_id = learning.theme_skill(_uid(user))
            theme = learning.skill_theme(skill_id) if skill_id is not None else None
            css = theme.css if theme else ""
    return Response(css, media_type="text/css", headers={"Cache-Control": "no-store"})


@router.post("/me/theme")
def choose_theme(
    request: Request,
    choice: Annotated[ThemeChoice, Form()],
    user: UserDep,
    learning: LearningDep,
) -> Response:
    learning.store.set_theme_choice(_uid(user), choice)
    return redirect("/me", request)


@router.post("/me/theme/design")
async def redesign_theme(request: Request, user: UserDep, learning: LearningDep) -> Response:
    skill_id = learning.theme_skill(_uid(user))
    if skill_id is None:
        return notice(request, "Set a goal first: the theme is designed for what you learn.")
    try:
        await learning.design_theme(skill_id)
    except AIError as error:
        return notice(request, f"No new theme this time: {error} The current one stays.")
    learning.store.set_theme_choice(_uid(user), ThemeChoice.SKILL)
    return redirect("/me", request)


@router.post("/me/known")
def add_known(
    request: Request,
    skill_id: Annotated[int, Form()],
    level: Annotated[Level, Form()],
    years: Annotated[float, Form(ge=0, le=60)],
    user: UserDep,
    learning: LearningDep,
) -> HTMLResponse:
    learning.graph.get(skill_id)
    learning.store.put_known(_uid(user), KnownSkill(skill_id=skill_id, level=level, years=years))
    return render(
        request,
        "fragments/skill_row.html",
        skill=learning.graph.get(skill_id),
        known=KnownSkill(skill_id=skill_id, level=level, years=years),
        has_children=bool(learning.graph.children(skill_id)),
        just_saved=True,
    )


@router.post("/me/known/{skill_id}/delete")
def remove_known(skill_id: int, user: UserDep, learning: LearningDep) -> Response:
    learning.store.remove_known(_uid(user), skill_id)
    return Response(status_code=200)


@router.post("/me/weekly")
def weekly(
    request: Request,
    minutes: Annotated[int, Form(ge=20, le=2400)],
    user: UserDep,
    learning: LearningDep,
) -> Response:
    learning.store.set_weekly_minutes(_uid(user), minutes)
    return redirect("/me", request)


@router.get("/me/skills")
def browse_skills(
    request: Request, user: UserDep, learning: LearningDep, parent: int | None = None
) -> HTMLResponse:
    graph = learning.graph
    profile = learning.store.profile(_uid(user))
    known = {k.skill_id: k for k in profile.known}
    skills = graph.children(parent) if parent is not None else graph.roots()
    return render(
        request,
        "skills.html",
        tab="me",
        parent=graph.get(parent) if parent is not None else None,
        trail=list(reversed(graph.ancestors(parent))) if parent is not None else [],
        rows=[(skill, known.get(skill.id), bool(graph.children(skill.id))) for skill in skills],
    )


@router.get("/me/goal")
def goal_page(request: Request, user: UserDep, learning: LearningDep) -> HTMLResponse:
    profile = learning.store.profile(_uid(user))
    graph = learning.graph
    groups = [(root, [root, *_descendants(learning, root.id)]) for root in graph.roots()]
    return render(
        request,
        "goal.html",
        tab="me",
        goal=profile.goal,
        groups=groups,
        kinds=list(GoalKind),
        can_suggest=learning.ai.grader is not None,
    )


def _descendants(learning: Learning, skill_id: int) -> list[Any]:
    found = []
    for child in learning.graph.children(skill_id):
        found += [child, *_descendants(learning, child.id)]
    return found


@router.post("/me/goal/suggest")
async def suggest_goal(
    request: Request,
    text: Annotated[str, Form(min_length=3, max_length=1000)],
    user: UserDep,
    learning: LearningDep,
) -> HTMLResponse:
    try:
        proposal = await propose_goal(learning.ai.require_grader(), learning.graph, text)
    except AIError as error:
        return notice(request, f"No suggestion this time: {error} Pick the skills below instead.")
    return render(
        request,
        "fragments/goal_proposal.html",
        proposal=proposal,
        skills=[learning.graph.named(name) for name in proposal.skills],
        kinds=list(GoalKind),
    )


@router.post("/me/goal")
def save_goal(
    request: Request,
    kind: Annotated[GoalKind, Form()],
    description: Annotated[str, Form(min_length=1, max_length=200)],
    skill_ids: Annotated[list[int], Form(min_length=1)],
    user: UserDep,
    learning: LearningDep,
) -> Response:
    user_id = _uid(user)
    for skill_id in skill_ids:
        learning.graph.get(skill_id)
    before = learning.overview(user_id).gap.skill_ids
    goal = Goal(
        kind=kind, description=description, target_skill_ids=tuple(dict.fromkeys(skill_ids))
    )
    learning.store.set_goal(user_id, goal)
    after = learning.overview(user_id).gap.skill_ids
    if not before:
        return redirect("/path", request)
    diff = diff_paths(before, after)

    def joined(ids: tuple[int, ...]) -> str:
        return ",".join(map(str, ids))

    return redirect(
        f"/path?kept={joined(diff.kept)}&added={joined(diff.added)}&dropped={joined(diff.dropped)}",
        request,
    )


@router.get("/me/cv")
def cv_page(request: Request, user: UserDep, learning: LearningDep) -> HTMLResponse:
    return render(request, "cv.html", tab="me", can_read=learning.ai.grader is not None)


@router.post("/me/cv")
async def read_cv_text(
    request: Request,
    cv: Annotated[str, Form(min_length=20, max_length=20_000)],
    user: UserDep,
    learning: LearningDep,
) -> HTMLResponse:
    try:
        found = await read_cv(learning.ai.require_grader(), learning.graph, cv)
    except AIError as error:
        return notice(
            request, f"The CV could not be read: {error} You can add skills by hand instead."
        )
    return render(
        request,
        "fragments/cv_proposal.html",
        found=[(known, learning.graph.get(known.skill_id)) for known in found],
        levels=list(Level),
    )


@router.post("/me/cv/apply")
async def apply_cv(request: Request, user: UserDep, learning: LearningDep) -> Response:
    form = await request.form()
    for raw_id in form.getlist("skill_ids"):
        skill_id = int(str(raw_id))
        learning.graph.get(skill_id)
        learning.store.put_known(
            _uid(user),
            KnownSkill(
                skill_id=skill_id,
                level=Level(str(form.get(f"level_{skill_id}", Level.BASIC))),
                years=float(str(form.get(f"years_{skill_id}", 0)) or 0),
            ),
        )
    return redirect("/me", request)
