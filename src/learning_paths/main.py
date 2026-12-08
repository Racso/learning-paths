"""The ASGI application: JSON API and web UI over one `Learning` service.

Run with `uv run uvicorn learning_paths.main:app --reload`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic_settings import BaseSettings, SettingsConfigDict

from learning_paths.ai import build_ai_services
from learning_paths.api.routes import router as api_router
from learning_paths.core.skill_graph import SkillGraph
from learning_paths.demo import install_bundle
from learning_paths.learning import Learning
from learning_paths.store import Store, make_engine
from learning_paths.web import STATIC_DIR
from learning_paths.web.ratelimit import Buckets, Limit, RateLimit
from learning_paths.web.routes import NoUserError, redirect
from learning_paths.web.routes import router as web_router


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LP_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///learning_paths.db"
    rate_limit: bool = True
    """Per-IP limits in two tiers (D19): every request, and requests that reach a model."""
    rate_burst: int = 20
    rate_per_minute: float = 60
    ai_rate_burst: int = 3
    ai_rate_per_minute: float = 6
    proxy_hops: int = 0
    """How many proxies sit in front of the app; 0 trusts no X-Forwarded-For."""


def create_app(learning: Learning | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if learning is None:
            graph = SkillGraph.bundled()
            store = Store(make_engine(AppSettings().database_url))
            install_bundle(store, graph)
            app.state.learning = Learning(graph, store, build_ai_services())
        else:
            app.state.learning = learning
        yield

    app = FastAPI(title="Learning Paths", lifespan=lifespan)

    @app.exception_handler(NoUserError)
    async def ask_who(request: Request, _: NoUserError) -> Response:
        return redirect("/welcome", request)

    app.include_router(api_router)
    app.include_router(web_router)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    settings = AppSettings()
    if settings.rate_limit:
        app.add_middleware(
            RateLimit,
            general=Buckets(Limit(settings.rate_burst, settings.rate_per_minute)),
            ai=Buckets(Limit(settings.ai_rate_burst, settings.ai_rate_per_minute)),
            proxy_hops=settings.proxy_hops,
        )
    return app


app = create_app()
