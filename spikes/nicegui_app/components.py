from collections.abc import Callable

from nicegui import ui

from spikes.shared.map_layout import MAP_WIDTH, NodePosition, map_height, node_positions, trail_path
from spikes.shared.mock_data import (
    MAX_SKILL_LEVEL,
    PATH,
    PLAYER,
    KnownSkill,
    PathStep,
    StepStatus,
)

R_PENTOMINO = (
    (0, 0, 0, 0, 0),
    (0, 0, 1, 1, 0),
    (0, 1, 1, 0, 0),
    (0, 0, 1, 0, 0),
    (0, 0, 0, 0, 0),
)


def element(*classes: str, tag: str = "div") -> ui.element:
    return ui.element(tag).classes(" ".join(classes))


def text(content: str, *classes: str, tag: str = "span") -> ui.label:
    label = ui.label(content).classes(" ".join(classes))
    label.tag = tag
    return label


def format_duration(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if hours else f"{rest} min"


def xp_fill_style() -> str:
    return f"width: {min(PLAYER.xp / PLAYER.xp_to_next_level, 1) * 100:.1f}%"


def panel(index: int, *extra_classes: str) -> ui.element:
    return element("lp-panel", "lp-rise", *extra_classes).style(f"--i: {index}")


def player_card() -> Callable[[], None]:
    with panel(0):
        with element("lp-player"):
            with element("lp-emblem"):
                for row in R_PENTOMINO:
                    for cell in row:
                        element("is-on" if cell else "", tag="span")
            with element():
                text(PLAYER.handle, "lp-handle", "lp-neon", tag="h2")
                with element():
                    text(PLAYER.title, "lp-muted")
                level = text("", "lp-badge")
                level.bind_text_from(PLAYER, "level", lambda value: f"{value}")
        with element("lp-xp"):
            with element("lp-xp__track"):
                fill = element("lp-xp__fill").style(xp_fill_style())
            with element("lp-xp__label"):
                text("XP", "lp-muted")
                xp_label = text("", "lp-muted", "lp-number")
        with element("lp-chips"):
            with element("lp-chip", "lp-chip--streak"):
                text("🔥", "lp-flame")
                text(f"{PLAYER.streak_days} day streak")
            with element("lp-chip", "lp-chip--dust"):
                text("✦")
                dust = text("")
                dust.bind_text_from(PLAYER, "stardust", lambda value: f"{value} stardust")

    def update() -> None:
        fill.style(xp_fill_style())
        xp_label.set_text(f"{PLAYER.xp} / {PLAYER.xp_to_next_level}")

    update()
    return update


def skill_row(skill: KnownSkill) -> None:
    is_kitchen = skill.family == "Kitchen"
    with element("lp-skill", "lp-skill--kitchen" if is_kitchen else ""):
        with element():
            text(skill.name, "lp-skill__name")
            text(skill.family, "lp-tag", "lp-tag--kitchen" if is_kitchen else "lp-tag--code")
        with element("lp-pips"):
            for pip in range(MAX_SKILL_LEVEL):
                element("lp-pip", "is-on" if pip < skill.level else "")
        text(f"{skill.years:g} years", "lp-muted")


def skills_panel() -> None:
    with panel(1):
        text("Inventory", "lp-title", tag="h2")
        with element("lp-skills"):
            for skill in PLAYER.skills:
                skill_row(skill)


@ui.refreshable
def quest_panel() -> None:
    with panel(2, "lp-quest"):
        text(PLAYER.goal.kind, "lp-quest__kind")
        text(PLAYER.goal.title, "lp-quest__title", tag="h2")
        text(PLAYER.goal.tagline, "lp-muted")
        with element("lp-chips"):
            with element("lp-chip", "lp-chip--time"):
                text(f"⏱ {format_duration(PATH.minutes_left)} left")
            with element("lp-chip", "lp-chip--xp"):
                text(f"{PATH.completed_count} / {len(PATH.steps)} steps")


def star_row(earned: int) -> None:
    with element("lp-node__stars"):
        for index in range(3):
            text("★", "" if index < earned else "is-off")


def map_node(
    step: PathStep,
    position: NodePosition,
    on_select: Callable[[PathStep], None],
) -> ui.element:
    node = element("lp-node", f"is-{step.status.value}", tag="button")
    node.style(f"left: {position.x / MAP_WIDTH * 100:.2f}%; top: {position.y:.0f}px")
    with node:
        text(str(step.id))
        if step.status is StepStatus.DONE:
            star_row(step.stars)
        text(step.title, "lp-node__label")
    if step.status is not StepStatus.LOCKED:
        node.on("click", lambda _event, chosen=step: on_select(chosen))
    return node


def trail_svg(positions: list[NodePosition]) -> str:
    height = map_height(len(positions))
    reached = [
        position
        for position, step in zip(positions, PATH.steps, strict=True)
        if step.status is not StepStatus.LOCKED
    ]
    return (
        f'<svg class="lp-map__svg" viewBox="0 0 {MAP_WIDTH} {height}" preserveAspectRatio="none">'
        f'<path class="lp-trail" d="{trail_path(positions)}"/>'
        f'<path class="lp-trail lp-trail--lit" d="{trail_path(reached)}"/></svg>'
    )


@ui.refreshable
def map_panel(on_select: Callable[[PathStep], None]) -> None:
    positions = node_positions(len(PATH.steps))
    with panel(3):
        text("Path to the stars", "lp-title", tag="h2")
        with (
            element("lp-map").style("margin-top: 14px"),
            element("lp-map__canvas").style(f"height: {map_height(len(PATH.steps))}px"),
        ):
            ui.html(trail_svg(positions), sanitize=False, tag="span")
            previous_chapter = ""
            for step, position in zip(PATH.steps, positions, strict=True):
                if step.chapter != previous_chapter:
                    text(step.chapter, "lp-chapter").style(f"top: {position.y + 40:.0f}px")
                    previous_chapter = step.chapter
                node = map_node(step, position, on_select)
                if step.status is StepStatus.CURRENT:
                    node.run_method("scrollIntoView", {"block": "center"})


def reward_block(stars: int, xp: int) -> None:
    with element("lp-reward"):
        with element("lp-reward__stars"):
            for _ in range(stars):
                text("★")
        text(f"+{xp} XP")


@ui.refreshable
def step_panel(
    step: PathStep | None, reward: tuple[int, int] | None, on_complete: Callable[[], None]
) -> None:
    with panel(4):
        if step is None:
            text("Path complete", "lp-step__title", tag="h2")
            text(f"You reached {PATH.goal}. Look up.", "lp-muted")
            if reward:
                reward_block(*reward)
            return
        text(step.chapter, "lp-muted")
        text(step.title, "lp-step__title", tag="h2")
        text(step.why)
        with element("lp-chips"):
            with element("lp-chip", "lp-chip--time"):
                text(f"⏱ {step.minutes} min")
            with element("lp-chip", "lp-chip--xp"):
                text(f"+{step.xp} XP")
        if step.transfers_from:
            with element("lp-transfer"):
                text(f"Transfers from {step.transfers_from}")
        if step.status is StepStatus.CURRENT:
            ui.button("Complete step", color=None, on_click=on_complete).classes("lp-btn").props(
                "unelevated no-caps"
            )
        if reward:
            reward_block(*reward)


def signature() -> None:
    with element("lp-signature"):
        text("Made with ")
        text("♠", "lp-spade")
        text(" by Racso")
