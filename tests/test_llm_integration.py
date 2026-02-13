"""
Tests for LLM integration modules:
    - llm_service (Ollama wrapper)
    - prompt_builder (PersonaProfile → prompts)
    - message_generator (end-to-end orchestrator)

All tests mock Ollama HTTP calls — no live LLM needed.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from services.llm_service import (
    OllamaGenerationError,
    OllamaService,
    OllamaUnavailableError,
    get_llm_service,
)
from services.prompt_builder import BANNED_PHRASES, CHANNEL_SPECS, PromptBuilder

# Try importing PersonaProfile for v2 tests
try:
    from pipeline.schemas import (
        CommunicationPreferences,
        EmojiProfile,
        IntensityLevel,
        LinguisticSignature,
        PersonaProfile,
        ToneClassification,
    )
    HAS_SCHEMAS = True
except ImportError:
    HAS_SCHEMAS = False


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_persona_v1():
    """V1-style persona dict (from synthesis/persona.py)."""
    return {
        "basic_info": {
            "name": "Arjun Mehta",
            "role": "Senior ML Engineer",
            "company": "DeepSignal AI",
            "location": "Bengaluru",
        },
        "linguistic_fingerprint": {
            "formality_score": 35.0,
            "technical_jargon": ["pytorch", "lora", "inference"],
        },
        "interests_clusters": {
            "professional": ["MLOps", "LLMs", "LoRA fine-tuning"],
        },
    }


@pytest.fixture
def mock_persona_v2():
    """V2-style PersonaProfile (Pydantic model)."""
    if not HAS_SCHEMAS:
        pytest.skip("pipeline.schemas not available")
    return PersonaProfile(
        name="Arjun Mehta",
        role="Senior ML Engineer",
        company="DeepSignal AI",
        seniority="Senior",
        industry="AI/ML",
        communication=CommunicationPreferences(
            tone=ToneClassification.CASUAL,
            formality_score=35.0,
            emoji_style=IntensityLevel.MODERATE,
            slang_style=IntensityLevel.MODERATE,
            hinglish_detected=True,
            preferred_channel_tones={
                "email": "balanced",
                "linkedin": "casual",
                "whatsapp": "casual",
            },
        ),
        outreach_hooks=[
            "Reference their LoRA trainer project — 200+ stars",
            "Mention their MLOps blog post on model serving",
            "Ask about their experience deploying on 8GB VRAM",
        ],
        tone_mirroring_guide="Match casual, tech-heavy style with light slang",
        professional_interests=["MLOps", "LLMs", "LoRA"],
        technical_jargon=["pytorch", "lora", "inference", "embeddings"],
    )


@pytest.fixture
def user_context():
    return {
        "your_name": "Test Sender",
        "your_company": "OutreachCo",
        "pitch": "AI-powered developer tools for ML teams",
    }


# ═══════════════════════════════════════════════════════════════════════════════
# OLLAMA SERVICE TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestOllamaService:
    def test_health_check_when_available(self):
        """Health check returns proper structure when Ollama is running."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "models": [
                {"name": "llama3:8b", "size": 4700000000},
                {"name": "mistral:7b", "size": 4100000000},
            ]
        }

        with patch("services.llm_service.requests.get", return_value=mock_response):
            service = OllamaService()
            health = service.health_check(force=True)

            assert health["available"] is True
            assert health["model"] == "llama3:8b"  # highest priority
            assert len(health["models"]) == 2
            assert health["error"] is None

    def test_health_check_when_unavailable(self):
        """Health check returns error when Ollama is not running."""
        import requests as req

        with patch("services.llm_service.requests.get", side_effect=req.ConnectionError):
            service = OllamaService()
            health = service.health_check(force=True)

            assert health["available"] is False
            assert health["model"] is None
            assert health["models"] == []
            assert "not running" in health["error"].lower()

    def test_health_check_no_models(self):
        """Health check when Ollama runs but no models installed."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"models": []}

        with patch("services.llm_service.requests.get", return_value=mock_response):
            service = OllamaService()
            health = service.health_check(force=True)

            assert health["available"] is False
            assert "no models installed" in health["error"].lower()

    def test_model_fallback_chain(self):
        """If preferred model isn't installed, falls back to next in chain."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "models": [{"name": "phi3:mini"}]  # not top priority
        }

        with patch("services.llm_service.requests.get", return_value=mock_response):
            service = OllamaService()
            health = service.health_check(force=True)

            assert health["available"] is True
            assert health["model"] == "phi3:mini"

    def test_generate_success(self):
        """Successful text generation."""
        service = OllamaService()
        service._active_model = "llama3:8b"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": "Hello, this is a test response.",
            "eval_count": 8,
            "total_duration": 1000000000,
        }

        with patch("services.llm_service.requests.post", return_value=mock_response):
            result = service.generate("Say hello")
            assert result == "Hello, this is a test response."

    def test_generate_raises_when_unavailable(self):
        """Generation raises OllamaUnavailableError when not connected."""
        import requests as req

        with patch("services.llm_service.requests.get", side_effect=req.ConnectionError):
            service = OllamaService()
            with pytest.raises(OllamaUnavailableError):
                service.generate("test prompt")

    def test_health_check_caching(self):
        """Repeated health checks use cached results."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "models": [{"name": "llama3:8b"}]
        }

        with patch("services.llm_service.requests.get", return_value=mock_response) as mock_get:
            service = OllamaService()
            service.health_check(force=True)
            service.health_check()  # should use cache
            service.health_check()  # should use cache

            assert mock_get.call_count == 1  # Only one actual HTTP call


# ═══════════════════════════════════════════════════════════════════════════════
# PROMPT BUILDER TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestPromptBuilder:
    def test_build_prompts_all_channels(self, mock_persona_v1, user_context):
        """Builds prompts for all 3 default channels."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v1, user_context)

        assert "email" in prompts
        assert "linkedin" in prompts
        assert "whatsapp" in prompts

        for channel, data in prompts.items():
            assert "system" in data
            assert "prompt" in data
            assert len(data["system"]) > 0
            assert len(data["prompt"]) > 0

    def test_persona_context_included(self, mock_persona_v1, user_context):
        """Persona name, role, company appear in prompt."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v1, user_context, ["email"])

        prompt_text = prompts["email"]["prompt"]
        assert "Arjun Mehta" in prompt_text
        assert "Senior ML Engineer" in prompt_text
        assert "DeepSignal AI" in prompt_text

    def test_anti_ai_rules_in_system_prompt(self, mock_persona_v1, user_context):
        """System prompt contains banned phrase warnings."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v1, user_context, ["email"])

        system = prompts["email"]["system"]
        assert "NEVER use" in system or "banned" in system.lower()

    @pytest.mark.skipif(not HAS_SCHEMAS, reason="pipeline.schemas not available")
    def test_hinglish_instructions(self, mock_persona_v2, user_context):
        """Hinglish persona gets Hinglish instructions in prompt."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v2, user_context, ["whatsapp"])

        prompt_text = prompts["whatsapp"]["prompt"]
        assert "hinglish" in prompt_text.lower()

    @pytest.mark.skipif(not HAS_SCHEMAS, reason="pipeline.schemas not available")
    def test_outreach_hooks_in_prompt(self, mock_persona_v2, user_context):
        """Outreach hooks appear in the prompt."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v2, user_context, ["linkedin"])

        prompt_text = prompts["linkedin"]["prompt"]
        assert "LoRA" in prompt_text
        assert "hook" in prompt_text.lower() or "opening" in prompt_text.lower()

    def test_channel_word_limits_in_system(self, mock_persona_v1, user_context):
        """Each channel has its word range in the system prompt."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v1, user_context)

        for channel, spec in CHANNEL_SPECS.items():
            system = prompts[channel]["system"]
            lo, hi = spec["word_range"]
            assert str(lo) in system and str(hi) in system

    def test_user_offering_in_prompt(self, mock_persona_v1, user_context):
        """User's pitch and name appear in the prompt."""
        builder = PromptBuilder()
        prompts = builder.build_prompts(mock_persona_v1, user_context, ["email"])

        prompt_text = prompts["email"]["prompt"]
        assert "Test Sender" in prompt_text
        assert "OutreachCo" in prompt_text
        assert "AI-powered developer tools" in prompt_text

    def test_v1_and_v2_both_work(self, mock_persona_v1, user_context):
        """Prompt builder handles both v1 dict and v2 Pydantic."""
        builder = PromptBuilder()

        # v1 dict
        prompts_v1 = builder.build_prompts(mock_persona_v1, user_context, ["email"])
        assert "Arjun Mehta" in prompts_v1["email"]["prompt"]

        # v2 Pydantic (if available)
        if HAS_SCHEMAS:
            persona_v2 = PersonaProfile(
                name="Arjun Mehta",
                role="Senior ML Engineer",
            )
            prompts_v2 = builder.build_prompts(persona_v2, user_context, ["email"])
            assert "Arjun Mehta" in prompts_v2["email"]["prompt"]


# ═══════════════════════════════════════════════════════════════════════════════
# MESSAGE GENERATOR TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestMessageGenerator:
    def test_raises_when_ollama_unavailable(self, mock_persona_v1, user_context):
        """Generator raises clear error when Ollama is not running."""
        import requests as req

        with patch("services.llm_service.requests.get", side_effect=req.ConnectionError):
            from services.message_generator import generate_outreach_messages

            with pytest.raises(OllamaUnavailableError):
                generate_outreach_messages(mock_persona_v1, user_context)

    def test_output_structure(self, mock_persona_v1, user_context):
        """Generated output has correct structure."""
        # Mock both health check and generation
        mock_health = MagicMock()
        mock_health.status_code = 200
        mock_health.json.return_value = {
            "models": [{"name": "llama3:8b"}]
        }

        mock_gen = MagicMock()
        mock_gen.status_code = 200
        mock_gen.json.return_value = {
            "response": "Subject: Quick question about your ML work\n\nThis is a test email body about your LoRA project.",
            "eval_count": 20,
            "total_duration": 2000000000,
        }

        with patch("services.llm_service.requests.get", return_value=mock_health), \
             patch("services.llm_service.requests.post", return_value=mock_gen):
            from services.message_generator import generate_outreach_messages
            # Reset singleton to pick up mocked health
            import services.llm_service
            services.llm_service._instance = None

            result = generate_outreach_messages(
                mock_persona_v1, user_context, channels=["email"],
            )

            assert result["success"] is True
            assert "email" in result["messages"]
            assert "subject" in result["messages"]["email"]
            assert "body" in result["messages"]["email"]
            assert "word_count" in result["messages"]["email"]
            assert result["metadata"]["model"] == "llama3:8b"

    def test_email_subject_parsing(self):
        """Email parser correctly extracts subject line."""
        from services.message_generator import _parse_email

        raw = "Subject: Quick question about your work\n\nHey, I noticed your LoRA project is amazing."
        parsed = _parse_email(raw)
        assert parsed["subject"] == "Quick question about your work"
        assert "LoRA project" in parsed["body"]
        assert parsed["word_count"] > 0

    def test_email_parsing_no_subject(self):
        """Email parser handles missing subject gracefully."""
        from services.message_generator import _parse_email

        raw = "Hey, I noticed your LoRA project is amazing.\nLet's chat about it sometime."
        parsed = _parse_email(raw)
        # First line becomes subject when no explicit "Subject:" prefix
        assert parsed["subject"] == "Hey, I noticed your LoRA project is amazing."
        assert parsed["body"] != ""
        assert parsed["word_count"] > 0

    def test_dm_parsing(self):
        """DM parser returns clean body."""
        from services.message_generator import _parse_dm

        raw = "Your LoRA trainer project is sick 🔥 building something similar — quick chat?"
        parsed = _parse_dm(raw)
        assert parsed["body"] == raw
        assert parsed["word_count"] > 0

    def test_clean_message_text(self):
        """Cleans LLM artifacts from output."""
        from services.message_generator import _clean_message_text

        dirty = "Here's the message:\n\nYour project is awesome."
        clean = _clean_message_text(dirty)
        assert clean == "Your project is awesome."
