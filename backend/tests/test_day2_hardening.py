import os
import sys
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, backend_dir)

from app import app
from tools.web_search import WebSearchTool

client = TestClient(app)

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
