"""Themes: the default look and the bundled alternatives (D16, D17).

Every colour, font and radius in the UI is a design token (a CSS custom property). A theme
is a stylesheet loaded after the default one: it overrides tokens and may restyle the
atmosphere. Astronomy is the base stylesheet itself; every other theme is a file.
"""

from enum import StrEnum


class ThemeChoice(StrEnum):
    ASTRONOMY = "astronomy"
    PAPER = "paper"
    TERMINAL = "terminal"
    BLUEPRINT = "blueprint"
    LAGOON = "lagoon"
    HARBOUR = "harbour"
    COBALT = "cobalt"
    LANTERN = "lantern"
    ORBIT = "orbit"
    MIDNIGHT = "midnight"

    @classmethod
    def parse(cls, raw: str) -> "ThemeChoice":
        """A stored choice, or astronomy when the theme it named no longer exists."""
        try:
            return cls(raw)
        except ValueError:
            return cls.ASTRONOMY
