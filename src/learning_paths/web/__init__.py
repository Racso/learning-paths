"""The web UI: server-rendered Jinja pages and HTMX fragments over the `Learning` service (D3)."""

from pathlib import Path

from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from markupsafe import Markup

HERE = Path(__file__).parent
STATIC_DIR = HERE / "static"

_markdown = MarkdownIt("commonmark", {"html": False})


def render_markdown(text: str) -> Markup:
    """Markdown from the AI to HTML. Raw HTML in the source is escaped, not rendered."""
    return Markup(_markdown.render(text))


def format_minutes(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours} h {rest} min"
    return f"{hours} h" if hours else f"{rest} min"


templates = Jinja2Templates(directory=HERE / "templates")
templates.env.filters["markdown"] = render_markdown
templates.env.filters["duration"] = format_minutes
