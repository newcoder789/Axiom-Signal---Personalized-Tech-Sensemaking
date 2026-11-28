import os
import sys

# Configure UTF-8 stdout on Windows
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# Ensure backend root is on sys.path and load environment variables first
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app import app
from auth import get_current_user

client = TestClient(app)


@pytest.fixture(autouse=True)
def _override_auth():
    app.dependency_overrides[get_current_user] = lambda: "00000000-0000-4000-8000-000000000001"
    yield
    app.dependency_overrides.pop(get_current_user, None)

# -----------------------------------------------------------------------------
# 1. Backend Health Check
# -----------------------------------------------------------------------------
def test_backend_health():
    """Verify backend health endpoint is online and returns status healthy."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "healthy"
    assert "timestamp" in data
    print("  [PASS] test_backend_health: status 200, healthy")


# -----------------------------------------------------------------------------
# 2. Invalid Input Validation (422)
# -----------------------------------------------------------------------------
def test_invalid_verdict_input_missing_topic():
    """Verify missing required topic returns 422 Unprocessable Entity."""
    response = client.post("/api/verdict", json={
        "content": "some notes without topic"
    })
    assert response.status_code == 422
    print("  [PASS] test_invalid_verdict_input_missing_topic: status 422")


# -----------------------------------------------------------------------------
# 3. Valid Verdict Execution (Unit Test with Mock)
# -----------------------------------------------------------------------------
def test_valid_verdict_schema_mocked():
    """
    Verify /api/verdict returns expected authentic schema without synthetic demo injection.
    """
    mock_verdict = MagicMock()
    mock_verdict.verdict = "explore"
    mock_verdict.confidence = 0.78
    mock_verdict.reasoning = "Comprehensive analysis indicates positive adoption."
    mock_verdict.timeline = "3 months"
    mock_verdict.action_items = ["Prototype service", "Benchmark throughput"]
    mock_verdict.reason_codes = ["RULE_3_EXPLORE"]

    mock_reality = MagicMock()
    mock_reality.feasibility = "high"
    mock_reality.market_signal = "strong"
    mock_reality.hype_score = 4
    mock_reality.risk_factors = ["Learning curve"]
    mock_reality.evidence_summary = "Verified adoption metrics."

    mock_result = {
        "verdict": mock_verdict,
        "reality_check": mock_reality,
        "tool_evidence": {
            "freshness": {"is_model_likely_outdated": False},
            "market": {"adoption": "high"},
            "friction": {"overall_friction": 0.25}
        },
        "sources": [{"title": "Official Docs", "url": "https://example.com"}],
        "ledger": {"context": "test"}
    }

    mock_axiom = MagicMock()
    mock_axiom.run.return_value = mock_result

    with patch("app.get_axiom", return_value=mock_axiom):
        response = client.post("/api/verdict", json={
            "topic": "FastAPI",
            "content": "Evaluating for new microservice",
            "context": {
                "profile": "developer",
                "experienceLevel": "intermediate",
                "riskTolerance": "medium"
            }
        })

        assert response.status_code == 200
        data = response.json()

        # Authentic fields check
        assert data["verdict"] == "explore"
        assert data["confidence"] == 0.78
        assert data["reasoning"] == "Comprehensive analysis indicates positive adoption."
        assert len(data["actionItems"]) == 2
        assert data["actionItems"][0]["text"] == "Prototype service"
        assert data["toolEvidence"]["freshness"]["is_model_likely_outdated"] is False
        assert data["analysis"]["feasibility"] == "high"

        # P0.1 REQUIREMENT: Confirm NO synthetic mock markers exist in backend payload
        assert "isDemo" not in data or data["isDemo"] is False
        print("  [PASS] test_valid_verdict_schema_mocked: authentic schema verified without mock injection")


# -----------------------------------------------------------------------------
# 4. Backend Failure Handling (500)
# -----------------------------------------------------------------------------
def test_backend_failure_handling():
    """Verify backend raises 500 when pipeline returns no verdict or crashes."""
    mock_axiom = MagicMock()
    mock_axiom.run.side_effect = RuntimeError("Simulated pipeline failure")

    with patch("app.get_axiom", return_value=mock_axiom):
        response = client.post("/api/verdict", json={
            "topic": "CrashTopic",
            "content": "",
            "context": {}
        })
        assert response.status_code == 500
        assert "Verdict generation failed" in response.json()["detail"]
        print("  [PASS] test_backend_failure_handling: status 500 with error detail")


# -----------------------------------------------------------------------------
# 5. Missing Credentials Handling
# -----------------------------------------------------------------------------
def test_missing_credentials_handling():
    """Verify ChatGroq / LLM failure due to missing key produces a clean 500 error."""
    mock_axiom = MagicMock()
    mock_axiom.run.side_effect = ValueError("GROQ_API_KEY is not set")

    with patch("app.get_axiom", return_value=mock_axiom):
        response = client.post("/api/verdict", json={
            "topic": "NoKeyTopic",
            "content": "",
            "context": {}
        })
        assert response.status_code == 500
        assert "GROQ_API_KEY is not set" in response.json()["detail"]
        print("  [PASS] test_missing_credentials_handling: status 500 with credential error")


# -----------------------------------------------------------------------------
# 6. Live Integration Test (End-to-End through LangGraph & Groq)
# -----------------------------------------------------------------------------
@pytest.mark.live
def test_live_verdict_execution():
    """
    Real live end-to-end integration test through FastAPI -> LangGraph -> Groq -> Verdict.
    """
    if "GROQ_API_KEY" not in os.environ:
        print("  [SKIP] test_live_verdict_execution: GROQ_API_KEY not configured")
        return

    print("  [RUNNING] Live end-to-end request through FastAPI -> LangGraph -> Groq...")
    response = client.post("/api/verdict", json={
        "topic": "FastAPI",
        "content": "Evaluating for high-performance Python microservices",
        "context": {
            "profile": "backend developer",
            "experienceLevel": "3 years",
            "riskTolerance": "medium",
            "timeHorizon": "1 month"
        }
    })

    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["pursue", "explore", "watchlist", "ignore"]
    assert 0.0 <= data["confidence"] <= 1.0
    assert len(data["reasoning"]) > 20
    assert isinstance(data["actionItems"], list)
    assert "toolEvidence" in data
    assert "analysis" in data
    print(f"  [PASS] test_live_verdict_execution: LIVE response verdict={data['verdict']} ({data['confidence']})")


# -----------------------------------------------------------------------------
# Direct Execution Runner
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    print("\n" + "="*70)
    print("AXIOM P0.1 TEST SUITE EXECUTION")
    print("="*70)
    
    tests = [
        ("Backend Health Check", test_backend_health),
        ("Invalid Input (Missing Topic)", test_invalid_verdict_input_missing_topic),
        ("Valid Verdict Schema (Mocked Unit)", test_valid_verdict_schema_mocked),
        ("Backend Failure Handling", test_backend_failure_handling),
        ("Missing Credentials Handling", test_missing_credentials_handling),
        ("Live End-to-End Verdict Execution", test_live_verdict_execution),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        print(f"\nRunning: {name}...")
        try:
            test_func()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  [FAIL] {name}: {e}")
            import traceback
            traceback.print_exc()
            
    print("\n" + "="*70)
    print(f"TEST RESULTS: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("="*70 + "\n")
    if failed > 0:
        sys.exit(1)
