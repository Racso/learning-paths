from fastapi import FastAPI
from fastapi.testclient import TestClient

from learning_paths.web.ratelimit import Buckets, Limit, RateLimit, client_ip


def test_a_bucket_allows_the_burst_then_refills_at_the_rate() -> None:
    now = [0.0]
    buckets = Buckets(Limit(burst=2, per_minute=60), clock=lambda: now[0])
    assert buckets.take("a") == 0
    assert buckets.take("a") == 0
    assert buckets.take("a") == 1.0
    assert buckets.take("b") == 0
    now[0] = 1.0
    assert buckets.take("a") == 0


def test_the_client_is_the_address_the_outermost_proxy_saw() -> None:
    headers = [(b"x-forwarded-for", b"6.6.6.6, 1.2.3.4, 10.0.0.7, 10.0.0.8")]
    scope = {"headers": headers, "client": ("10.0.0.1", 1)}
    assert client_ip(scope, proxy_hops=3) == "1.2.3.4"
    assert client_ip(scope, proxy_hops=0) == "10.0.0.1"
    assert client_ip({"headers": [], "client": ("10.0.0.1", 1)}, proxy_hops=3) == "10.0.0.1"


def test_ai_routes_have_their_own_stricter_tier() -> None:
    app = FastAPI()

    @app.post("/me/cv")
    def cv() -> str:
        return "ok"

    @app.get("/me")
    def me() -> str:
        return "ok"

    frozen = lambda: 0.0  # noqa: E731
    app.add_middleware(
        RateLimit,
        general=Buckets(Limit(10, 60), clock=frozen),
        ai=Buckets(Limit(1, 60), clock=frozen),
    )
    client = TestClient(app)
    assert client.post("/me/cv").status_code == 200
    limited = client.post("/me/cv")
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "1"
    assert client.get("/me").status_code == 200
    htmx = client.post("/me/cv", headers={"HX-Request": "true"})
    assert htmx.status_code == 200
    assert "Too many requests" in htmx.text
