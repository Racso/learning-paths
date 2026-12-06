from collections.abc import Callable
from pathlib import Path

from nicegui import ui

from spikes.nicegui_app import components
from spikes.shared.mock_data import PATH, PLAYER, PathStep, complete_current_step

SHARED_THEME = Path(__file__).parent.parent / "shared" / "theme.css"
OVERRIDES = Path(__file__).parent / "overrides.css"


class Session:
    def __init__(self) -> None:
        self.selected: PathStep | None = PATH.current_step
        self.reward: tuple[int, int] | None = None
        self.update_player_card: Callable[[], None] = lambda: None

    def select(self, step: PathStep) -> None:
        self.selected = step
        self.reward = None
        self.render_step()

    def render_step(self) -> None:
        components.step_panel.refresh(self.selected, self.reward, self.complete)

    def complete(self) -> None:
        finished = complete_current_step(PATH)
        if finished is None:
            return
        PLAYER.xp += finished.xp
        if PLAYER.xp >= PLAYER.xp_to_next_level:
            PLAYER.xp -= PLAYER.xp_to_next_level
            PLAYER.level += 1
        self.reward = (finished.stars, finished.xp)
        self.selected = PATH.current_step
        self.update_player_card()
        components.map_panel.refresh()
        components.quest_panel.refresh()
        self.render_step()


@ui.page("/")
def index() -> None:
    ui.add_css(SHARED_THEME.read_text())
    ui.add_css(OVERRIDES.read_text())
    ui.query("body").classes("lp-body")
    session = Session()
    components.element("lp-stars")
    components.element("lp-crt")
    with components.element("lp-shell"):
        with components.element("lp-column"):
            session.update_player_card = components.player_card()
            components.skills_panel()
            components.quest_panel()
        with components.element("lp-column"):
            components.map_panel(session.select)
            components.step_panel(session.selected, session.reward, session.complete)
    components.signature()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(port=8102, reload=False, show=False, dark=True, title="Learning paths: NiceGUI")
