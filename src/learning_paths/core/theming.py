"""Themes: the default look, bundled alternatives, and one designed by the AI per skill (D16).

Every colour, font and radius in the UI is a design token (a CSS custom property). A theme
is a stylesheet loaded after the default one: it overrides tokens and may restyle the
atmosphere. An AI theme starts with the same freedom as a bundled one, minus the ability
to load anything from outside except web fonts.
"""

import re
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from learning_paths.core.ai import Prompt, StructuredModel


class ThemeChoice(StrEnum):
    ASTRONOMY = "astronomy"
    PAPER = "paper"
    TERMINAL = "terminal"
    SKILL = "skill"
    """The theme designed for the skill being learned now; astronomy until there is one."""


BUNDLED = (ThemeChoice.PAPER, ThemeChoice.TERMINAL)
"""Themes shipped as files. Astronomy is the base stylesheet itself."""


class Theme(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(description="Two or three words.")
    summary: str = Field(description="One sentence on the idea behind the look.")
    css: str = Field(description="The stylesheet, loaded after the default one.")


_SYSTEM = """\
You are a visual designer who writes CSS. You restyle a small learning web app, used on a
phone, so it feels like the world of the technology the learner is studying.
"""

_ALLOWED_IMPORT = re.compile(r"@import\s+url\(\s*[\"']?https://fonts\.googleapis\.com/[^)]*\)\s*;")
_ANY_IMPORT = re.compile(r"@import\s+(?:url\([^)]*\)|\"[^\"]*\"|'[^']*')[^;]*;")
_REMOTE_URL = re.compile(r"url\(\s*[\"']?(?!data:|#)[^)]*\)")


def clean_css(css: str) -> str:
    """Keep Google Fonts imports and inline data; drop anything else fetched from outside."""
    fonts = _ALLOWED_IMPORT.findall(css)
    body = _ANY_IMPORT.sub("", css)
    body = _REMOTE_URL.sub("none", body)
    return "\n".join([*fonts, body.replace("</", "<\\/").strip()]) + "\n"


def theme_prompt(skill: str, tokens: str, classes: list[str]) -> Prompt:
    return Prompt(
        system=_SYSTEM,
        user=f"""\
Design a theme for someone learning {skill}. Draw on its culture: its logo colours, its
documentation, its tools, its jokes. Recognisable, but tasteful.

The default stylesheet starts with these design tokens:
```css
{tokens}
```

The markup uses these classes: {", ".join(classes)}.
The page body is `.lp-body`; `.lp-stars` and `.lp-crt` are decorative full-screen layers.

Write a stylesheet that overrides the tokens in `:root` and may restyle anything else,
including the background and the decorative layers.
- Keep every text readable: at least 4.5:1 contrast for body text on its surface.
- Keep the layout: do not change sizes, positions, display or spacing of components.
- Fonts only through `@import url(https://fonts.googleapis.com/...)`. No other external
  resources: images only as CSS gradients or data URIs.
- Under 150 lines.""",
    )


async def design_theme(
    author: StructuredModel, skill: str, tokens: str, classes: list[str]
) -> Theme:
    theme = await author.complete(theme_prompt(skill, tokens, classes), Theme)
    return theme.model_copy(update={"css": clean_css(theme.css)})
