from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from learning_paths.core.ai import AIServices
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.core.theming import clean_css
from learning_paths.demo import install_bundle
from learning_paths.learning import Learning, bundled_themes, theme_brief
from learning_paths.main import create_app
from learning_paths.store import Store, make_engine


@pytest.fixture
def client() -> Iterator[TestClient]:
    graph = SkillGraph.bundled()
    store = Store(make_engine("sqlite://"))
    install_bundle(store, graph)
    with TestClient(create_app(Learning(graph, store, AIServices()))) as client:
        client.post("/welcome/1", follow_redirects=False)
        yield client


def test_clean_css_keeps_web_fonts_and_inline_data_only() -> None:
    css = clean_css(
        "@import url('https://fonts.googleapis.com/css2?family=A:wght@4;6&display=swap');\n"
        "@import url(https://elsewhere.example/x.css);\n"
        ":root { --a: 1 } .x { background: url(https://elsewhere.example/t.png) }"
        " .y { background: url(data:image/png;base64,AA) }"
    )
    assert css.startswith("@import url('https://fonts.googleapis.com/")
    assert "elsewhere" not in css
    assert ":root { --a: 1 }" in css
    assert "url(data:image/png;base64,AA)" in css


def test_bundled_themes_and_the_brief_for_the_designer() -> None:
    assert {"Python", "FastAPI"} <= bundled_themes().keys()
    tokens, classes = theme_brief()
    assert "--lp-accent:" in tokens
    assert "lp-btn" in classes


def test_the_chosen_theme_is_served(client: TestClient) -> None:
    assert client.get("/theme.css").text == ""
    client.post("/me/theme", data={"choice": "paper"})
    assert "Fraunces" in client.get("/theme.css").text
    client.post("/me/theme", data={"choice": "skill"})
    served = client.get("/theme.css").text
    assert served in {theme.css for theme in bundled_themes().values()}
    assert "Match my skill" in client.get("/me").text
