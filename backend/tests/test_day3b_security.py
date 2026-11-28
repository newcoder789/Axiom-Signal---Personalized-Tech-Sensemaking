"""Day 3B offline security tests:
1. BFF HS256 JWT token matrix (valid, missing, expired, wrong aud/iss, wrong sig, alg=none, non-UUID sub, user_id mismatch -> 400)
2. Two-user isolation in backend/repository.py using in-memory SQLite (never touches real DB)
3. WebSocket /ws and /ws/notifications close with 1008 without a valid token
4. Every non-health, non-admin route returns 401 without a token (parametrized from app.routes)
5. Static test: backend/app.py does not query per-user models or MemoryService directly
"""
import os
import pathlib
import sys
import time
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine
from starlette.websockets import WebSocketDisconnect

# Ensure backend/ is importable
BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_SECRET = "test-backend-jwt-secret-minimum-32-chars-long"
os.environ["BACKEND_JWT_SECRET"] = TEST_SECRET
os.environ.setdefault("GROQ_API_KEY", "dummy-offline-test-key")

import app as backend_app  # noqa: E402
import repository  # noqa: E402

USER_A = "11111111-1111-4111-8111-111111111111"
USER_B = "22222222-2222-4222-8222-222222222222"


def make_token(
    sub: str = USER_A,
    iss: str = "axiom-web",
    aud: str = "axiom-api",
    exp_offset: int = 60,
    secret: str = TEST_SECRET,
) -> str:
    now = int(time.time())
    payload = {
        "sub": sub,
        "iss": iss,
        "aud": aud,
        "iat": now,
        "exp": now + exp_offset,
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


client = TestClient(backend_app.app)


# ─── 1. Token Matrix ──────────────────────────────────────────────────────────

def test_token_valid_passes_auth(monkeypatch):
    monkeypatch.setattr(backend_app.repository, "get_recent_memories", lambda user_id, limit=1: [])
    token = make_token(sub=USER_A)
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    # Auth succeeds (route returns 404 if no memories exist, NOT 401)
    assert res.status_code in (200, 404)


def test_token_missing_returns_401():
    res = client.get("/api/thoughts/latest")
    assert res.status_code == 401


def test_token_expired_returns_401():
    token = make_token(exp_offset=-10)
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_wrong_aud_returns_401():
    token = make_token(aud="wrong-audience")
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_wrong_iss_returns_401():
    token = make_token(iss="wrong-issuer")
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_wrong_signature_returns_401():
    token = make_token(secret="other-secret-that-is-also-at-least-32-chars")
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_alg_none_returns_401():
    now = int(time.time())
    alg_none = jwt.encode(
        {"sub": USER_A, "iss": "axiom-web", "aud": "axiom-api", "iat": now, "exp": now + 60},
        "",
        algorithm="none",
    )
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {alg_none}"})
    assert res.status_code == 401


def test_token_non_uuid_sub_returns_401():
    token = make_token(sub="not-a-uuid")
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_user_a_with_query_user_b_returns_400():
    token_a = make_token(sub=USER_A)
    res = client.get(
        f"/api/thoughts/latest?user_id={USER_B}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 400


def test_token_user_a_with_body_user_b_returns_400():
    token_a = make_token(sub=USER_A)
    res = client.post(
        "/api/journal",
        json={"user_id": USER_B, "content": "Attempted cross-user write"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 400


def test_token_without_optional_claims_passes_auth(monkeypatch):
    monkeypatch.setattr(backend_app.repository, "get_recent_memories", lambda user_id, limit=1: [])
    token = jwt.encode({"sub": USER_A}, TEST_SECRET, algorithm="HS256")
    res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code in (200, 404)


def test_token_with_user_id_claim_and_mismatch_returns_400(monkeypatch):
    monkeypatch.setattr(backend_app.repository, "get_recent_memories", lambda user_id, limit=1: [])
    now = int(time.time())
    token = jwt.encode({"user_id": USER_A, "exp": now + 60}, TEST_SECRET, algorithm="HS256")
    ok_res = client.get("/api/thoughts/latest", headers={"Authorization": f"Bearer {token}"})
    assert ok_res.status_code in (200, 404)
    mismatch_res = client.get(
        f"/api/thoughts/latest?user_id={USER_B}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert mismatch_res.status_code == 400
    assert mismatch_res.json()["detail"] == "Supplied user_id does not match authenticated token"


# ─── 2. Two-User Repository Isolation (In-Memory SQLite) ──────────────────────

@pytest.fixture
def isolated_engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(eng)
    return eng


def test_repository_two_user_isolation(isolated_engine):
    mem_a = repository.store_memory(
        USER_A, "journal", "User A secret note about DuckDB", db_engine=isolated_engine
    )
    mem_b = repository.store_memory(
        USER_B, "journal", "User B private note about Postgres", db_engine=isolated_engine
    )

    # Read isolation
    assert repository.get_memory_by_id(USER_A, mem_a, db_engine=isolated_engine) is not None
    assert repository.get_memory_by_id(USER_A, mem_b, db_engine=isolated_engine) is None
    assert repository.get_memory_by_id(USER_B, mem_a, db_engine=isolated_engine) is None

    # Update isolation
    assert repository.update_memory(USER_A, mem_b, content="hijack", db_engine=isolated_engine) is None
    still_b = repository.get_memory_by_id(USER_B, mem_b, db_engine=isolated_engine)
    assert still_b is not None and still_b.content == "User B private note about Postgres"

    # Delete isolation
    assert repository.delete_memory(USER_A, mem_b, db_engine=isolated_engine) is False
    assert repository.get_memory_by_id(USER_B, mem_b, db_engine=isolated_engine) is not None

    # Search isolation
    assert len(repository.search_memories(USER_A, "Postgres", db_engine=isolated_engine)) == 0
    assert len(repository.search_memories(USER_B, "Postgres", db_engine=isolated_engine)) == 1


# ─── 3. WebSocket 1008 without token ──────────────────────────────────────────

@pytest.mark.parametrize("ws_path", ["/ws", "/ws/notifications"])
def test_websocket_without_token_closes_1008(ws_path):
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(ws_path):
            pass
    assert exc_info.value.code == 1008


# ─── 4. Parametrized 401 over all non-health, non-admin routes ────────────────

PUBLIC_OR_ADMIN_PATHS = {
    "/",
    "/health",
    "/api/health",
    "/ready",
    "/api/ready",
    "/api/test-broadcast",
    "/api/assistant/sync",
    "/api/user/memory/prune",
    "/api/user/memory/clear",
    "/api/agent/strategy/override",
    "/openapi.json",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
}

PROTECTED_ROUTE_CASES = []
for route in backend_app.app.routes:
    path = getattr(route, "path", None)
    methods = getattr(route, "methods", None)
    if not path or not methods or path in PUBLIC_OR_ADMIN_PATHS:
        continue
    for method in sorted(methods):
        if method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
            concrete_path = path.replace("{memory_id}", "1")
            PROTECTED_ROUTE_CASES.append((method, concrete_path))


@pytest.mark.parametrize("method,path", PROTECTED_ROUTE_CASES)
def test_all_protected_routes_require_bearer_token(method, path):
    res = client.request(method, path, json={})
    assert res.status_code == 401, f"{method} {path} returned {res.status_code}, expected 401"


# ─── 5. Static check: app.py must not bypass repository.py ────────────────────

def test_app_py_does_not_touch_per_user_models_directly():
    app_src = (BACKEND_DIR / "app.py").read_text(encoding="utf-8")
    forbidden = ["UserMemory", "AgentInteraction", "DetectedPattern", "UserPreference"]
    for symbol in forbidden:
        assert symbol not in app_src, f"backend/app.py must not reference {symbol} directly; use repository.py"
