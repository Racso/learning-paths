from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from learning_paths.core.ai import AIServices
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.demo import install_bundle
from learning_paths.learning import Learning
from learning_paths.main import create_app
from learning_paths.store import Store, make_engine


@pytest.fixture
def client() -> Iterator[TestClient]:
    graph = SkillGraph.bundled()
    store = Store(make_engine("sqlite://"))
    install_bundle(store, graph)
    with TestClient(create_app(Learning(graph, store, AIServices()))) as client:
        yield client


def test_root_skills_are_listed(client: TestClient) -> None:
    response = client.get("/api/skills/roots")
    assert response.status_code == 200
    assert len(response.json()) == 40


def test_unknown_skill_is_a_404(client: TestClient) -> None:
    assert client.get("/api/skills/-1/children").status_code == 404


def test_without_keys_every_capability_is_off(client: TestClient) -> None:
    assert not any(client.get("/api/capabilities").json().values())


def test_transcription_without_a_key_fails_with_a_message(client: TestClient) -> None:
    response = client.post("/api/transcribe", files={"audio": ("a.webm", b"...")})
    assert response.status_code == 503
    assert "not available" in response.json()["detail"]


def test_pages_ask_who_is_learning_first(client: TestClient) -> None:
    response = client.get("/path", follow_redirects=False)
    assert response.headers["location"] == "/welcome"


def test_a_new_learner_sets_a_goal_and_sees_the_path(client: TestClient) -> None:
    client.post("/welcome", data={"name": "Grace"})
    assert client.get("/me").status_code == 200
    client.post("/me/known", data={"skill_id": 26, "level": "expert", "years": 8})
    response = client.post(
        "/me/goal", data={"kind": "stack", "description": "Go", "skill_ids": [52]}
    )
    assert response.status_code == 200
    page = client.get("/path").text
    assert "Chart the course" in page
    assert "not configured" in page
