"""Persistence on SQLite through SQLModel (D1, D11).

Tables are private to this module: callers get core models back, so the rest of
the code never depends on how a profile or a course is laid out in rows.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Field, Session, SQLModel, col, create_engine, select

from learning_paths.core.content import Module, Syllabus
from learning_paths.core.profile import Goal, GoalKind, KnownSkill, Level, Profile
from learning_paths.core.theming import Theme, ThemeChoice


def _now() -> datetime:
    return datetime.now(UTC)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    weekly_minutes: int = 140
    created_at: datetime = Field(default_factory=_now)


class _KnownSkillRow(SQLModel, table=True):
    __tablename__ = "known_skill"

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    skill_id: int = Field(primary_key=True)
    level: Level
    years: float


class _GoalRow(SQLModel, table=True):
    __tablename__ = "goal"

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    kind: GoalKind
    description: str
    target_skill_ids: list[int] = Field(sa_column=Column(JSON, nullable=False))


class _CourseRow(SQLModel, table=True):
    __tablename__ = "course"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    skill_id: int
    syllabus: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    batch_id: str | None = None
    created_at: datetime = Field(default_factory=_now)


class _ModuleRow(SQLModel, table=True):
    __tablename__ = "module"

    course_id: int = Field(foreign_key="course.id", primary_key=True)
    index: int = Field(primary_key=True)
    content: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))


class _CompletionRow(SQLModel, table=True):
    __tablename__ = "completion"

    course_id: int = Field(foreign_key="course.id", primary_key=True)
    index: int = Field(primary_key=True)
    completed_at: datetime = Field(default_factory=_now)


class _ThemeRow(SQLModel, table=True):
    __tablename__ = "theme"

    skill_id: int = Field(primary_key=True)
    content: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))


class _ThemeChoiceRow(SQLModel, table=True):
    __tablename__ = "theme_choice"

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    choice: ThemeChoice


class Course(SQLModel):
    """A course as the rest of the app sees it: the syllabus and what is written so far."""

    id: int
    skill_id: int
    syllabus: Syllabus
    modules: dict[int, Module]
    completed: set[int]
    batch_id: str | None


def make_engine(url: str = "sqlite:///learning_paths.db") -> Engine:
    """An engine with the tables created. `sqlite://` is one in-memory database for all threads."""
    in_memory = url == "sqlite://"
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool if in_memory else None,
    )
    SQLModel.metadata.create_all(engine)
    return engine


class Store:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with Session(self._engine, expire_on_commit=False) as session:
            yield session
            session.commit()

    # Users and profiles

    def create_user(self, name: str) -> User:
        with self._session() as session:
            user = User(name=name)
            session.add(user)
            session.flush()
            session.refresh(user)
            return user

    def users(self) -> list[User]:
        with self._session() as session:
            return list(session.exec(select(User).order_by(col(User.created_at))))

    def user(self, user_id: int) -> User | None:
        with self._session() as session:
            return session.get(User, user_id)

    def profile(self, user_id: int) -> Profile:
        with self._session() as session:
            user = session.get(User, user_id)
            if user is None:
                raise LookupError(f"No user {user_id}")
            rows = session.exec(select(_KnownSkillRow).where(_KnownSkillRow.user_id == user_id))
            goal_row = session.get(_GoalRow, user_id)
            goal = (
                Goal(
                    kind=goal_row.kind,
                    description=goal_row.description,
                    target_skill_ids=tuple(goal_row.target_skill_ids),
                )
                if goal_row
                else None
            )
            return Profile(
                known=tuple(
                    KnownSkill(skill_id=r.skill_id, level=r.level, years=r.years) for r in rows
                ),
                goal=goal,
                weekly_minutes=user.weekly_minutes,
            )

    def put_known(self, user_id: int, known: KnownSkill) -> None:
        with self._session() as session:
            session.merge(_KnownSkillRow(user_id=user_id, **known.model_dump()))

    def remove_known(self, user_id: int, skill_id: int) -> None:
        with self._session() as session:
            row = session.get(_KnownSkillRow, (user_id, skill_id))
            if row:
                session.delete(row)

    def set_goal(self, user_id: int, goal: Goal | None) -> None:
        with self._session() as session:
            if current := session.get(_GoalRow, user_id):
                session.delete(current)
                session.flush()
            if goal:
                session.add(
                    _GoalRow(
                        user_id=user_id,
                        kind=goal.kind,
                        description=goal.description,
                        target_skill_ids=list(goal.target_skill_ids),
                    )
                )

    def set_weekly_minutes(self, user_id: int, minutes: int) -> None:
        with self._session() as session:
            user = session.get(User, user_id)
            if user:
                user.weekly_minutes = minutes

    # Courses

    def _load(self, session: Session, row: _CourseRow) -> Course:
        assert row.id is not None
        modules = session.exec(select(_ModuleRow).where(_ModuleRow.course_id == row.id))
        completions = session.exec(
            select(_CompletionRow.index).where(_CompletionRow.course_id == row.id)
        )
        return Course(
            id=row.id,
            skill_id=row.skill_id,
            syllabus=Syllabus.model_validate(row.syllabus),
            modules={m.index: Module.model_validate(m.content) for m in modules},
            completed=set(completions),
            batch_id=row.batch_id,
        )

    def courses(self, user_id: int) -> dict[int, Course]:
        """The user's courses by skill id."""
        with self._session() as session:
            rows = session.exec(select(_CourseRow).where(_CourseRow.user_id == user_id))
            return {row.skill_id: self._load(session, row) for row in rows}

    def course(self, user_id: int, skill_id: int) -> Course | None:
        return self.courses(user_id).get(skill_id)

    def add_course(self, user_id: int, skill_id: int, syllabus: Syllabus) -> Course:
        with self._session() as session:
            row = _CourseRow(
                user_id=user_id, skill_id=skill_id, syllabus=syllabus.model_dump(mode="json")
            )
            session.add(row)
            session.flush()
            return self._load(session, row)

    def set_batch(self, course_id: int, batch_id: str | None) -> None:
        with self._session() as session:
            row = session.get(_CourseRow, course_id)
            if row:
                row.batch_id = batch_id

    def put_module(self, course_id: int, index: int, module: Module) -> None:
        with self._session() as session:
            session.merge(
                _ModuleRow(course_id=course_id, index=index, content=module.model_dump(mode="json"))
            )

    def complete(self, course_id: int, index: int) -> None:
        with self._session() as session:
            if session.get(_CompletionRow, (course_id, index)) is None:
                session.add(_CompletionRow(course_id=course_id, index=index))

    # Themes (D16): designed once per skill, shared by every learner

    def theme(self, skill_id: int) -> Theme | None:
        with self._session() as session:
            row = session.get(_ThemeRow, skill_id)
            return Theme.model_validate(row.content) if row else None

    def put_theme(self, skill_id: int, theme: Theme) -> None:
        with self._session() as session:
            session.merge(_ThemeRow(skill_id=skill_id, content=theme.model_dump()))

    def theme_choice(self, user_id: int) -> ThemeChoice:
        with self._session() as session:
            row = session.get(_ThemeChoiceRow, user_id)
            return row.choice if row else ThemeChoice.ASTRONOMY

    def set_theme_choice(self, user_id: int, choice: ThemeChoice) -> None:
        with self._session() as session:
            session.merge(_ThemeChoiceRow(user_id=user_id, choice=choice))
