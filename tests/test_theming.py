from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from learning_paths.core.ai import AIServices
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.core.theming import ThemeChoice
from learning_paths.demo import install_bundle
from learning_paths.learning import Learning
from learning_paths.main import create_app
from learning_paths.store import Store, make_engine
from learning_paths.web import STATIC_DIR


@pytest.fixture
def client() -> Iterator[TestClient]:
    graph = SkillGraph.bundled()
    store = Store(make_engine("sqlite://"))
    install_bundle(store, graph)
    with TestClient(create_app(Learning(graph, store, AIServices()))) as client:
        client.post("/welcome/1", follow_redirects=False)
        yield client


def test_every_theme_but_astronomy_has_a_stylesheet() -> None:
    for choice in ThemeChoice:
        exists = (STATIC_DIR / "themes" / f"{choice.value}.css").is_file()
        assert exists is (choice is not ThemeChoice.ASTRONOMY)


def test_a_removed_theme_falls_back_to_astronomy() -> None:
    assert ThemeChoice.parse("skill") is ThemeChoice.ASTRONOMY
    assert ThemeChoice.parse("lagoon") is ThemeChoice.LAGOON


def test_the_chosen_theme_is_served(client: TestClient) -> None:
    assert client.get("/theme.css").text == ""
    client.post("/me/theme", data={"choice": "paper"})
    assert "Fraunces" in client.get("/theme.css").text
    client.post("/me/theme", data={"choice": "lantern"})
    assert "--lp-accent:" in client.get("/theme.css").text
    assert "Lantern" in client.get("/me").text
