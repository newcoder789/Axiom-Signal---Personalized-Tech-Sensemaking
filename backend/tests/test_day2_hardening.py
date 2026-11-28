import os
import sys
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from app import app
from auth import get_current_user
from tools.web_search import WebSearchTool

client = TestClient(app)


@pytest.fixture(autouse=True)
def _override_auth():
    app.dependency_overrides[get_current_user] = lambda: "00000000-0000-4000-8000-000000000001"
    yield
    app.dependency_overrides.pop(get_current_user, None)

def test_liveness_health():
    """Verify /health returns 200 without touching DB."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json().get("status") == "healthy"

def test_readiness_healthy():
    """Verify /ready returns 200 when all dependencies pass."""
    with patch.dict(os.environ, {"GROQ_API_KEY": "dummy_groq_key"}):
        with patch("database.engine.check_db_connection", return_value=True):
            resp = client.get("/ready")
            assert resp.status_code == 200
            assert resp.json()["status"] == "ready"
            assert resp.json()["checks"]["database"] == "ok"

def test_readiness_db_failure():
    """Verify /ready returns 503 and lists failing check when DB probe fails."""
    with patch.dict(os.environ, {"GROQ_API_KEY": "dummy_groq_key"}):
        with patch("database.engine.check_db_connection", return_value=False):
            resp = client.get("/ready")
            assert resp.status_code == 503
            assert "database" in resp.json()["failed_checks"]

def test_readiness_groq_missing():
    """Verify /ready returns 503 when GROQ_API_KEY is not set."""
    with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
        with patch("database.engine.check_db_connection", return_value=True):
            resp = client.get("/ready")
            assert resp.status_code == 503
            assert "groq_configured" in resp.json()["failed_checks"]

def test_deterministic_empty_web_search():
    """Verify web search returns empty results with no keys set without fabrication."""
    with patch.dict(os.environ, {"TAVILY_API_KEY": "", "SERP_API_KEY": ""}):
        tool = WebSearchTool()
        tool.tavily_api_key = None
        tool.serp_api_key = None
        output = tool.execute("TestFramework")
        assert output.structured_data["sources"] == []
        assert output.structured_data["search_available"] is False
        assert output.structured_data["reason"] == "no_search_api_key"
        assert output.confidence == 0.0

def test_rate_limit_surfaces_503():
    """Verify Groq rate limit surfaces as HTTP 503 with llm_rate_limited error."""
    mock_axiom = MagicMock()
    mock_axiom.run.side_effect = Exception("Rate limit reached for model openai/gpt-oss-20b: Limit 200000, Used 198127, Requested 4346. Please try again in 15m30s.")
    
    with patch("app.get_axiom", return_value=mock_axiom):
        resp = client.post("/api/verdict", json={"topic": "DuckDB", "content": "", "context": {}})
        assert resp.status_code == 503
        data = resp.json()
        assert data["error"] == "llm_rate_limited"
        assert data["retry_after_seconds"] == 930.0

def test_generic_pipeline_failure_surfaces_500():
    """Verify internal pipeline error surfaces as clean 500 without leaking stack trace."""
    mock_axiom = MagicMock()
    mock_axiom.run.side_effect = RuntimeError("Catastrophic matrix failure")
    
    with patch("app.get_axiom", return_value=mock_axiom):
        resp = client.post("/api/verdict", json={"topic": "BrokenPipe", "content": "", "context": {}})
        assert resp.status_code == 500
        assert "Verdict generation failed" in resp.json()["detail"]

def test_admin_token_protection():
    """Verify destructive memory wipe requires valid X-Admin-Token."""
    with patch.dict(os.environ, {"ADMIN_TOKEN": "test-admin-secret"}):
        # 1. Missing header -> 403
        resp_no_token = client.delete("/api/user/memory/clear")
        assert resp_no_token.status_code == 403
        
        # 2. Invalid header -> 403
        resp_bad_token = client.delete("/api/user/memory/clear", headers={"X-Admin-Token": "invalid"})
        assert resp_bad_token.status_code == 403
        
        # 3. Valid header -> 200
        with patch("memory.memory_service.MemoryService.clear_all_memories"):
            resp_valid = client.delete("/api/user/memory/clear", headers={"X-Admin-Token": "test-admin-secret"})
            assert resp_valid.status_code == 200
            assert resp_valid.json()["success"] is True

def test_debug_endpoint_removed():
    """Verify /api/debug/state is completely removed (404)."""
    resp = client.get("/api/debug/state")
    assert resp.status_code == 404

def test_production_no_database_url_raises():
    """Verify APP_ENV=production with no DATABASE_URL raises RuntimeError at startup."""
    import subprocess
    code = """
import os, sys
os.environ["APP_ENV"] = "production"
if "DATABASE_URL" in os.environ:
    del os.environ["DATABASE_URL"]
try:
    import database.engine as engine
    print("NO_RAISE")
except RuntimeError as e:
    print("RAISED_RUNTIME_ERROR:", str(e)[:30])
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=backend_dir,
        capture_output=True,
        text=True
    )
    assert "RAISED_RUNTIME_ERROR: FATAL: DATABASE_URL environme" in result.stdout

def test_development_fallback_sqlite_logs_warning(caplog):
    """Verify APP_ENV=development falls back to SQLite and logs a warning."""
    import importlib
    import database.engine as db_engine
    with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
        if "DATABASE_URL" in os.environ:
            del os.environ["DATABASE_URL"]
        with caplog.at_level("WARNING"):
            importlib.reload(db_engine)
            assert "Falling back to local SQLite" in caplog.text
            assert "sqlite" in str(db_engine.engine.url)

def test_memory_not_written_on_failure():
    """Assert nothing is written to memory on 429 rate limit or generic 500 error."""
    mock_memory_service = MagicMock()
    mock_memory_manager = MagicMock()
    
    # 1. On Rate Limit (429 -> 503)
    mock_axiom = MagicMock()
    mock_axiom.memory_manager = mock_memory_manager
    mock_axiom.run.side_effect = Exception("Rate limit reached for model openai/gpt-oss-20b: Limit 200000, Used 198127. Please try again in 10s.")
    
    with patch("app.get_axiom", return_value=mock_axiom), \
         patch("memory.memory_service.MemoryService.store_memory", mock_memory_service.store_memory):
        resp_429 = client.post("/api/verdict", json={"topic": "DuckDB", "content": "", "context": {}})
        assert resp_429.status_code == 503
        mock_memory_service.store_memory.assert_not_called()
        mock_memory_manager.process_verdict.assert_not_called()

    # 2. On Generic Failure (500)
    mock_axiom.run.side_effect = RuntimeError("Fatal pipeline crash")
    with patch("app.get_axiom", return_value=mock_axiom), \
         patch("memory.memory_service.MemoryService.store_memory", mock_memory_service.store_memory):
        resp_500 = client.post("/api/verdict", json={"topic": "CrashTest", "content": "", "context": {}})
        assert resp_500.status_code == 500
        mock_memory_service.store_memory.assert_not_called()
        mock_memory_manager.process_verdict.assert_not_called()

def test_admin_token_branches():
    """Verify admin token handling on destructive endpoints: missing (403), wrong (403), correct (200)."""
    with patch.dict(os.environ, {"ADMIN_TOKEN": "secret-admin-pass"}):
        # Missing
        assert client.delete("/api/user/memory/clear").status_code == 403
        # Wrong
        assert client.delete("/api/user/memory/clear", headers={"X-Admin-Token": "wrong-secret"}).status_code == 403
        # Correct (test DB only, mock execution)
        with patch("memory.memory_service.MemoryService.clear_all_memories"):
            resp = client.delete("/api/user/memory/clear", headers={"X-Admin-Token": "secret-admin-pass"})
            assert resp.status_code == 200
            assert resp.json()["success"] is True

def test_test_broadcast_endpoint_removed():
    """Verify /api/test-broadcast is removed (404)."""
    resp = client.get("/api/test-broadcast")
    assert resp.status_code == 404

def test_assistant_sync_protected_with_admin_token():
    """Verify /api/assistant/sync requires X-Admin-Token."""
    with patch.dict(os.environ, {"ADMIN_TOKEN": "sync-secret"}):
        # Missing -> 403
        assert client.post("/api/assistant/sync").status_code == 403
        # Wrong -> 403
        assert client.post("/api/assistant/sync", headers={"X-Admin-Token": "wrong"}).status_code == 403
        # Correct -> 200 (mock data_bridge.sync_now)
        with patch("app.data_bridge.sync_now", return_value={"success": True, "synced": 5}):
            resp = client.post("/api/assistant/sync", headers={"X-Admin-Token": "sync-secret"})
            assert resp.status_code == 200
            assert resp.json()["success"] is True

def test_memory_search_no_longer_hardcoded_similarity():
    """Verify /api/memory/search returns similarity as actual float or null, not hardcoded 0.85/0.9."""
    mock_mem_1 = MagicMock(
        id=1,
        content_type="decision",
        content="PostgreSQL",
        metadata_={"verdict": "adopt", "confidence": 0.9},
    )
    mock_mem_2 = MagicMock(
        id=2,
        content_type="pattern",
        content="Prefers robust SQL",
        metadata_={"confidence": 0.8},
    )

    with patch("repository.search_memories", return_value=[mock_mem_1, mock_mem_2]):
        resp = client.post("/api/memory/search", json={"query": "PostgreSQL", "user_profile": "dev intermediate"})
        assert resp.status_code == 200
        matches = resp.json()["matches"]
        assert len(matches) == 2
        # Assert similarity is None (null in json), not 0.85 or 0.9
        assert matches[0]["similarity"] is None
        assert matches[1]["similarity"] is None

