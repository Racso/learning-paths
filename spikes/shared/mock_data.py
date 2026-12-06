"""Throwaway data for the UI spike (D3): a cook who codes Python wants to learn astrophysics."""

from enum import StrEnum

from pydantic import BaseModel


class StepStatus(StrEnum):
    DONE = "done"
    CURRENT = "current"
    LOCKED = "locked"


class KnownSkill(BaseModel):
    name: str
    family: str
    level: int
    years: float


class Goal(BaseModel):
    title: str
    kind: str
    tagline: str


class Player(BaseModel):
    handle: str
    title: str
    level: int
    xp: int
    xp_to_next_level: int
    streak_days: int
    stardust: int
    skills: list[KnownSkill]
    goal: Goal


class PathStep(BaseModel):
    id: int
    title: str
    chapter: str
    minutes: int
    xp: int
    status: StepStatus
    stars: int
    transfers_from: str | None
    why: str


class LearningPath(BaseModel):
    goal: str
    steps: list[PathStep]

    @property
    def current_step(self) -> PathStep | None:
        return next((step for step in self.steps if step.status is StepStatus.CURRENT), None)

    @property
    def minutes_left(self) -> int:
        return sum(step.minutes for step in self.steps if step.status is not StepStatus.DONE)

    @property
    def completed_count(self) -> int:
        return sum(1 for step in self.steps if step.status is StepStatus.DONE)


MAX_SKILL_LEVEL = 5

PLAYER = Player(
    handle="Racso",
    title="Kitchen Pythonista",
    level=7,
    xp=1340,
    xp_to_next_level=2000,
    streak_days=4,
    stardust=312,
    skills=[
        KnownSkill(name="Python", family="Code", level=4, years=9),
        KnownSkill(name="NumPy", family="Code", level=3, years=4),
        KnownSkill(name="Pandas", family="Code", level=3, years=4),
        KnownSkill(name="Knife skills", family="Kitchen", level=4, years=12),
        KnownSkill(name="Sauces", family="Kitchen", level=3, years=8),
        KnownSkill(name="Baking", family="Kitchen", level=2, years=3),
    ],
    goal=Goal(
        title="Astrophysics",
        kind="New field",
        tagline="From the oven to the stars",
    ),
)

PATH = LearningPath(
    goal="Astrophysics",
    steps=[
        PathStep(
            id=1,
            title="Units are recipes",
            chapter="Launch pad",
            minutes=20,
            xp=60,
            status=StepStatus.DONE,
            stars=3,
            transfers_from="Baking",
            why="Scaling a recipe is dimensional analysis with flour.",
        ),
        PathStep(
            id=2,
            title="Vectors in NumPy",
            chapter="Launch pad",
            minutes=20,
            xp=60,
            status=StepStatus.DONE,
            stars=2,
            transfers_from="NumPy",
            why="You already slice arrays; now they point somewhere.",
        ),
        PathStep(
            id=3,
            title="Calculus, just enough",
            chapter="Launch pad",
            minutes=40,
            xp=120,
            status=StepStatus.DONE,
            stars=3,
            transfers_from=None,
            why="Rates of change: how fast the sauce reduces, how fast a planet falls.",
        ),
        PathStep(
            id=4,
            title="Newton's gravity",
            chapter="Orbit",
            minutes=20,
            xp=80,
            status=StepStatus.CURRENT,
            stars=0,
            transfers_from=None,
            why="One equation that runs every orbit in this path.",
        ),
        PathStep(
            id=5,
            title="Simulate an orbit",
            chapter="Orbit",
            minutes=40,
            xp=150,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from="Python",
            why="A loop, a time step and a plot: your first solar system.",
        ),
        PathStep(
            id=6,
            title="Kepler's three laws",
            chapter="Orbit",
            minutes=20,
            xp=80,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from=None,
            why="Check your simulation against 400-year-old rules.",
        ),
        PathStep(
            id=7,
            title="Light is a spectrum",
            chapter="Starlight",
            minutes=20,
            xp=80,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from="Sauces",
            why="Reading a spectrum is tasting a sauce: find each ingredient.",
        ),
        PathStep(
            id=8,
            title="Stellar spectra with Pandas",
            chapter="Starlight",
            minutes=40,
            xp=150,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from="Pandas",
            why="Real star catalogues are just very large DataFrames.",
        ),
        PathStep(
            id=9,
            title="Astropy basics",
            chapter="Deep sky",
            minutes=40,
            xp=150,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from="Python",
            why="The library professionals use, on top of what you know.",
        ),
        PathStep(
            id=10,
            title="Measure a galaxy's distance",
            chapter="Deep sky",
            minutes=60,
            xp=300,
            status=StepStatus.LOCKED,
            stars=0,
            transfers_from=None,
            why="The boss level: redshift, Hubble's law and your own number.",
        ),
    ],
)


def complete_current_step(path: LearningPath, stars: int = 3) -> PathStep | None:
    """Mark the current step done and unlock the next one. Returns the step just completed."""
    current = path.current_step
    if current is None:
        return None
    current.status = StepStatus.DONE
    current.stars = stars
    following = next((step for step in path.steps if step.status is StepStatus.LOCKED), None)
    if following is not None:
        following.status = StepStatus.CURRENT
    return current
