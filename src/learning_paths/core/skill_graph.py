from collections.abc import Iterable, Iterator
from importlib import resources
from typing import Self

from pydantic import BaseModel, ConfigDict, TypeAdapter


class Skill(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    parent_id: int | None


class UnknownSkillError(KeyError):
    pass


_SKILL_LIST = TypeAdapter(list[Skill])


class SkillGraph:
    """The skill taxonomy as a forest: every skill has at most one parent."""

    def __init__(self, skills: Iterable[Skill]) -> None:
        self._by_id: dict[int, Skill] = {skill.id: skill for skill in skills}
        self._children: dict[int | None, list[Skill]] = {}
        for skill in sorted(self._by_id.values(), key=lambda skill: skill.name.lower()):
            self._children.setdefault(skill.parent_id, []).append(skill)

    @classmethod
    def from_json(cls, raw_json: str | bytes) -> Self:
        return cls(_SKILL_LIST.validate_json(raw_json))

    @classmethod
    def bundled(cls) -> Self:
        data_file = resources.files("learning_paths.core.data").joinpath("skills.json")
        return cls.from_json(data_file.read_bytes())

    def __iter__(self) -> Iterator[Skill]:
        return iter(self._by_id.values())

    def __len__(self) -> int:
        return len(self._by_id)

    def __contains__(self, skill_id: object) -> bool:
        return skill_id in self._by_id

    def get(self, skill_id: int) -> Skill:
        try:
            return self._by_id[skill_id]
        except KeyError:
            raise UnknownSkillError(skill_id) from None

    def named(self, name: str) -> Skill:
        try:
            return next(skill for skill in self._by_id.values() if skill.name == name)
        except StopIteration:
            raise UnknownSkillError(name) from None

    def roots(self) -> list[Skill]:
        return list(self._children.get(None, []))

    def children(self, skill_id: int) -> list[Skill]:
        self.get(skill_id)
        return list(self._children.get(skill_id, []))

    def ancestors(self, skill_id: int) -> list[Skill]:
        """Parents from the nearest up to the root.

        A parent id missing from the graph ends the chain instead of failing,
        because the bundled taxonomy is market-driven data, not a checked ontology.
        """
        chain: list[Skill] = []
        parent_id = self.get(skill_id).parent_id
        while parent_id is not None and parent_id in self._by_id:
            parent = self._by_id[parent_id]
            chain.append(parent)
            parent_id = parent.parent_id
        return chain
