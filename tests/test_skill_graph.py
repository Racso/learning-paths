import pytest

from learning_paths.core import Skill, SkillGraph, UnknownSkillError


@pytest.fixture
def bundled_graph() -> SkillGraph:
    return SkillGraph.bundled()


def test_bundled_graph_loads_every_skill(bundled_graph: SkillGraph) -> None:
    assert len(bundled_graph) == 100
    assert len(bundled_graph.roots()) == 40


def test_children_are_sorted_by_name(bundled_graph: SkillGraph) -> None:
    python_id = 75
    names = [skill.name for skill in bundled_graph.children(python_id)]
    assert names == sorted(names, key=str.lower)
    assert "FastAPI" in names


def test_ancestors_run_from_nearest_to_root(bundled_graph: SkillGraph) -> None:
    angular_id = 181
    assert [skill.name for skill in bundled_graph.ancestors(angular_id)] == [
        "TypeScript",
        "JavaScript",
    ]


def test_dangling_parent_ends_the_ancestor_chain() -> None:
    graph = SkillGraph([Skill(id=1, name="Orphan", parent_id=999)])
    assert graph.ancestors(1) == []


def test_unknown_skill_raises(bundled_graph: SkillGraph) -> None:
    with pytest.raises(UnknownSkillError):
        bundled_graph.children(-1)
