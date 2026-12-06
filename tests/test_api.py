from fastapi.testclient import TestClient

from learning_paths.api.app import app

client = TestClient(app)


def test_root_skills_are_listed() -> None:
    response = client.get("/skills/roots")
    assert response.status_code == 200
    assert len(response.json()) == 40


def test_unknown_skill_is_a_404() -> None:
    assert client.get("/skills/-1/children").status_code == 404
