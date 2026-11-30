"""
Unit tests for API Key Pool, 429 quota exhaustion handling, key rotation,
and cross-provider failover (Gemini <-> Sarvam <-> Deterministic).
"""
import pytest
from app.core.key_pool import ServiceKeyPool, gemini_key_pool, sarvam_key_pool
from app.workflows.consultation_graph import run_adk_response_graph


def test_key_pool_parses_comma_separated_keys(monkeypatch):
    """Test that comma-separated keys and fallback envs are loaded into the pool."""
    monkeypatch.setenv("TEST_PRIMARY_KEY", "key_alpha_12345678, key_beta_87654321")
    monkeypatch.setenv("TEST_FALLBACK_KEY", "key_gamma_11223344")

    pool = ServiceKeyPool(
        service_name="TestService",
        primary_env="TEST_PRIMARY_KEY",
        fallback_envs=["TEST_FALLBACK_KEY"],
    )
    assert len(pool.keys) == 3
    assert pool.keys[0] == "key_alpha_12345678"
    assert pool.keys[1] == "key_beta_87654321"
    assert pool.keys[2] == "key_gamma_11223344"
    assert pool.get_active_key() == "key_alpha_12345678"


def test_key_pool_rotates_on_exhaustion(monkeypatch):
    """Test that report_exhausted rotates to the next available key."""
    pool = ServiceKeyPool(
        service_name="TestRotate",
        primary_env="DUMMY_PRIMARY",
        fallback_envs=[],
    )
    pool.keys = ["key_1_12345678", "key_2_87654321", "key_3_99887766"]
    pool._current_index = 0

    assert pool.get_active_key() == "key_1_12345678"

    # Simulate key 1 hitting 429 / RESOURCE_EXHAUSTED
    new_key = pool.report_exhausted("key_1_12345678", "429 quota exceeded")
    assert new_key == "key_2_87654321"
    assert pool.get_active_key() == "key_2_87654321"

    # Simulate key 2 hitting 429
    new_key_2 = pool.report_exhausted("key_2_87654321", "RESOURCE_EXHAUSTED")
    assert new_key_2 == "key_3_99887766"
    assert pool.get_active_key() == "key_3_99887766"

    # Simulate key 3 hitting 429 (all keys exhausted)
    exhausted_all = pool.report_exhausted("key_3_99887766", "429")
    assert exhausted_all is None


def test_key_pool_exhaustion_detection():
    """Verify that is_exhaustion_error accurately detects 429 and quota errors."""
    pool = ServiceKeyPool("TestDetect", "DUMMY", [])
    assert pool.is_exhaustion_error(Exception("HTTP 429 Too Many Requests")) is True
    assert pool.is_exhaustion_error(Exception("google.genai.errors.APIError: RESOURCE_EXHAUSTED")) is True
    assert pool.is_exhaustion_error(Exception("Resource has been exhausted (e.g. check quota)")) is True
    assert pool.is_exhaustion_error(Exception("insufficient_quota")) is True
    assert pool.is_exhaustion_error(Exception("rate_limit_exceeded")) is True
    assert pool.is_exhaustion_error(Exception("Generic syntax error")) is False


@pytest.mark.anyio
async def test_cross_provider_failover_when_gemini_fails(monkeypatch):
    """When Gemini/ADK fails with 429 or timeout, LangGraph should seamlessly fall back to Sarvam LLM."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")

    # Mock Gemini to fail (exhausted / timeout)
    async def mock_failed_gemini(*args, **kwargs):
        raise TimeoutError("Gemini quota exhausted")

    # Mock Sarvam to succeed
    async def mock_successful_sarvam(*args, **kwargs):
        return "Sarvam fallback reply: Drink clean water and consult your PHC doctor."

    monkeypatch.setattr("app.workflows.consultation_graph.run_adk_voice_agent", mock_failed_gemini)
    monkeypatch.setattr("app.workflows.consultation_graph.generate_ai_response", mock_failed_gemini)
    monkeypatch.setattr("app.workflows.consultation_graph.generate_sarvam_chat_response", mock_successful_sarvam)

    res = await run_adk_response_graph(
        user_input="Morning nunchi fever undi",
        language="te",
        current_state="symptoms",
        history=[],
        symptoms_context=[{"name": "fever"}],
        rag_context=[],
        rag_trace={},
        llm_provider="gemini",  # preferred gemini fails, must failover to sarvam!
    )

    assert res["response_text"].startswith("Sarvam fallback reply: Drink clean water and consult your PHC doctor.")
    assert res["provider_used"] == "sarvam_llm"
    assert res["fallback_activated"] is False


@pytest.mark.anyio
async def test_cross_provider_failover_when_sarvam_fails(monkeypatch):
    """When Sarvam fails with 429 or timeout, LangGraph should seamlessly fall back to Gemini."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "LLM_PROVIDER", "sarvam")

    # Mock Sarvam to fail
    async def mock_failed_sarvam(*args, **kwargs):
        raise TimeoutError("Sarvam quota exhausted")

    # Mock Gemini to succeed
    async def mock_successful_gemini(*args, **kwargs):
        return "Gemini fallback reply: Please rest and visit your local ASHA worker."

    monkeypatch.setattr("app.workflows.consultation_graph.generate_sarvam_chat_response", mock_failed_sarvam)
    monkeypatch.setattr("app.workflows.consultation_graph.run_adk_voice_agent", mock_successful_gemini)

    res = await run_adk_response_graph(
        user_input="Kal raat se bukhar hai",
        language="hi",
        current_state="symptoms",
        history=[],
        symptoms_context=[{"name": "bukhar"}],
        rag_context=[],
        rag_trace={},
        llm_provider="sarvam",  # preferred sarvam fails, must failover to gemini!
    )

    assert res["response_text"].startswith("Gemini fallback reply: Please rest and visit your local ASHA worker.")
    assert res["provider_used"] == "google_adk"
    assert res["fallback_activated"] is False


@pytest.mark.anyio
async def test_deterministic_failover_when_all_providers_fail(monkeypatch):
    """When BOTH Gemini and Sarvam fail or run out of quota, system falls back to deterministic safely."""
    async def mock_failed(*args, **kwargs):
        raise TimeoutError("All AI providers exhausted")

    monkeypatch.setattr("app.workflows.consultation_graph.run_adk_voice_agent", mock_failed)
    monkeypatch.setattr("app.workflows.consultation_graph.generate_ai_response", mock_failed)
    monkeypatch.setattr("app.workflows.consultation_graph.generate_sarvam_chat_response", mock_failed)

    res = await run_adk_response_graph(
        user_input="Severe headache and fever",
        language="en",
        current_state="symptoms",
        history=[],
        symptoms_context=[{"name": "headache"}],
        rag_context=[],
        rag_trace={},
    )

    assert res["response_text"] is None
    assert res["provider_used"] == "deterministic"
    assert res["fallback_activated"] is True
