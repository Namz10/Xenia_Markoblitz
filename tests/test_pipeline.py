"""
Tests for the enhanced pipeline:
    - data_cleaner (Stage 1)
    - linguistic_engine (Stage 2)
    - persona_synthesizer (Stage 3)
    - schemas
    - full pipeline integration (stages 1-3)

ChromaDB / sentence-transformers tests are marked as optional
(skipped if not installed).
"""

from __future__ import annotations

import pytest

from pipeline.schemas import (
    BrevityPreference,
    CleanedProfile,
    CommunicationPreferences,
    EmojiProfile,
    HinglishProfile,
    IntensityLevel,
    LinguisticSignature,
    PersonaProfile,
    SlangProfile,
    TextSample,
    ToneClassification,
    VerbosityProfile,
)


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_scrape_results():
    """Simulates List[Dict] from existing scrapers."""
    return [
        {
            "platform": "twitter",
            "success": True,
            "data": {
                "profile": {
                    "name": "Arjun Mehta",
                    "description": "Senior ML Engineer at DeepSignal AI",
                    "bio": "Building production ML systems.",
                    "location": "Bengaluru",
                },
                "tweets": [
                    {"text": "ngl fine-tuning LoRA on 8GB VRAM is peak engineering 🔥"},
                    {"text": "just shipped our embeddings pipeline - 3x faster inference tbh"},
                ],
                "analysis": {
                    "tweet_count": 15,
                    "top_hashtags": ["mlops", "llm"],
                    "reply_ratio": 0.4,
                },
            },
            "raw_text": "",
            "metadata": {"handle": "@arjun_ml", "source_type": "core"},
        },
        {
            "platform": "github",
            "success": True,
            "data": {
                "profile": {
                    "name": "Arjun Mehta",
                    "company": "DeepSignal AI",
                    "bio": "ML infra nerd.",
                    "location": "Bengaluru, India",
                },
                "top_repos": [
                    {"name": "lora-trainer", "description": "Production LoRA fine-tuning toolkit", "topics": ["ml", "lora"]},
                ],
                "tech_stack": ["python", "pytorch", "docker"],
                "open_source_engagement": {"tier": "active", "score": 65},
            },
            "raw_text": "",
            "metadata": {"username": "arjunmehta", "source_type": "core"},
        },
    ]


@pytest.fixture
def formal_text():
    return (
        "Furthermore, the implementation of our enterprise-grade microservice "
        "architecture has demonstrated significant improvements in operational "
        "efficiency. Notwithstanding the initial challenges, the deployment "
        "pipeline has been successfully optimised. The team has consistently "
        "delivered high-quality results, which is a testament to our rigorous "
        "engineering practices."
    )


@pytest.fixture
def casual_text():
    return (
        "hey yo! just pushed a crazy update to the repo lol 🚀🔥 "
        "gonna be honest this new feature is kinda insane tbh "
        "ngl the old code was a mess bruh but we fixed it up "
        "lowkey vibes are immaculate rn 😎 slay"
    )


@pytest.fixture
def hinglish_text():
    return (
        "bhai aaj ka deploy bohot smooth tha, no rollback needed. "
        "yaar kya scene hai with Rust async? achha matlab koi batao. "
        "chalo suno, meri new repo dekho bhai."
    )


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 1 — DATA CLEANER
# ═══════════════════════════════════════════════════════════════════════════════

class TestDataCleaner:
    def test_clean_with_mock_scrape(self, mock_scrape_results):
        from pipeline.data_cleaner import DataCleaner
        cleaner = DataCleaner()
        profile = cleaner.clean(mock_scrape_results)

        assert isinstance(profile, CleanedProfile)
        assert profile.name == "Arjun Mehta"
        # Twitter has higher priority (score=30+) vs GitHub (score=20+)
        assert profile.twitter_handle == "@arjun_ml"
        assert profile.github_username == "arjunmehta"
        assert len(profile.text_samples) > 0
        assert profile.total_chars > 0
        assert "twitter" in profile.platforms_present

    def test_empty_input(self):
        from pipeline.data_cleaner import DataCleaner
        cleaner = DataCleaner()
        profile = cleaner.clean([])

        assert isinstance(profile, CleanedProfile)
        assert profile.name == ""
        assert len(profile.text_samples) == 0

    def test_source_priority_twitter_over_github(self):
        """Twitter source priority > GitHub for identity fields."""
        from pipeline.data_cleaner import DataCleaner

        results = [
            {
                "platform": "github",
                "success": True,
                "data": {"profile": {"name": "A. Mehta", "location": "India"}},
                "raw_text": "",
                "metadata": {"username": "amehta", "source_type": "core"},
            },
            {
                "platform": "twitter",
                "success": True,
                "data": {"profile": {"name": "Arjun Mehta", "location": "Bengaluru"}},
                "raw_text": "",
                "metadata": {"handle": "@arjun", "source_type": "core"},
            },
        ]

        cleaner = DataCleaner()
        profile = cleaner.clean(results)
        assert profile.name == "Arjun Mehta"       # Twitter wins
        assert profile.location == "Bengaluru"      # Twitter wins

    def test_failed_scrape_filtered(self):
        from pipeline.data_cleaner import DataCleaner
        results = [
            {"platform": "twitter", "success": False, "data": {}, "raw_text": "", "metadata": {}},
            {"platform": "github", "success": True,
             "data": {"profile": {"name": "Test User", "bio": "hello world"}},
             "raw_text": "", "metadata": {"username": "test", "source_type": "core"}},
        ]
        cleaner = DataCleaner()
        profile = cleaner.clean(results)
        assert profile.name == "Test User"
        assert "twitter" not in profile.platforms_present


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 2 — LINGUISTIC ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class TestLinguisticEngine:
    def test_formal_text_high_formality(self, formal_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=formal_text, platform="linkedin", source_type="post")],
            combined_text=formal_text,
            total_chars=len(formal_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert isinstance(sig, LinguisticSignature)
        assert sig.formality_score > 50, f"Formal text should score > 50, got {sig.formality_score}"
        assert sig.tone in (ToneClassification.FORMAL, ToneClassification.PROFESSIONAL)

    def test_casual_text_low_formality(self, casual_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=casual_text, platform="twitter", source_type="tweet")],
            combined_text=casual_text,
            total_chars=len(casual_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert sig.formality_score < 50, f"Casual text should score < 50, got {sig.formality_score}"
        assert sig.tone in (ToneClassification.CASUAL, ToneClassification.MIXED)

    def test_emoji_detection(self, casual_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=casual_text, platform="twitter")],
            combined_text=casual_text,
            total_chars=len(casual_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert sig.emoji.count > 0
        assert sig.emoji.style != IntensityLevel.NONE

    def test_slang_detection(self, casual_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=casual_text, platform="twitter")],
            combined_text=casual_text,
            total_chars=len(casual_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert sig.slang.count > 0
        assert len(sig.slang.detected_terms) > 0

    def test_hinglish_detection(self, hinglish_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=hinglish_text, platform="twitter")],
            combined_text=hinglish_text,
            total_chars=len(hinglish_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert sig.hinglish.detected is True
        assert sig.hinglish.confidence > 0.3
        assert len(sig.hinglish.evidence) > 0

    def test_hinglish_not_detected_in_english(self, formal_text):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(
            name="Test",
            text_samples=[TextSample(text=formal_text, platform="linkedin")],
            combined_text=formal_text,
            total_chars=len(formal_text),
        )
        engine = LinguisticEngine()
        sig = engine.analyze(profile)
        assert sig.hinglish.detected is False

    def test_empty_text_returns_default(self):
        from pipeline.linguistic_engine import LinguisticEngine
        profile = CleanedProfile(name="Test")
        engine = LinguisticEngine()
        sig = engine.analyze(profile)

        assert sig.formality_score == 50.0
        assert sig.tone == ToneClassification.PROFESSIONAL
        assert sig.total_words == 0


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 3 — PERSONA SYNTHESIZER
# ═══════════════════════════════════════════════════════════════════════════════

class TestPersonaSynthesizer:
    def test_basic_synthesis(self):
        from pipeline.persona_synthesizer import PersonaSynthesizer

        profile = CleanedProfile(
            name="Test User",
            role="Senior ML Engineer",
            company="DeepSignal AI",
            location="Bengaluru",
            platforms_present=["twitter", "github"],
        )
        sig = LinguisticSignature(
            formality_score=40.0,
            tone=ToneClassification.CASUAL,
            emoji=EmojiProfile(style=IntensityLevel.MODERATE, density=0.02, count=3),
            slang=SlangProfile(style=IntensityLevel.MODERATE, density=0.04, count=5),
            technical_jargon=["ml", "inference", "lora"],
        )

        syn = PersonaSynthesizer()
        persona = syn.synthesize(profile, sig)

        assert isinstance(persona, PersonaProfile)
        assert persona.name == "Test User"
        assert persona.seniority == "Senior"
        assert persona.communication.tone == ToneClassification.CASUAL
        assert persona.communication.emoji_style == IntensityLevel.MODERATE
        assert persona.pipeline_version == "2.0"

    def test_seniority_inference(self):
        from pipeline.persona_synthesizer import _infer_seniority
        assert _infer_seniority("CEO") == "Executive"
        assert _infer_seniority("VP of Product") == "Executive"
        assert _infer_seniority("Senior ML Engineer") == "Senior"
        assert _infer_seniority("Junior DevOps Engineer") == "Junior"
        assert _infer_seniority("Software Engineer") == "Professional"
        assert _infer_seniority("PhD Researcher") == "Student"
        assert _infer_seniority("") == "Professional"

    def test_outreach_hooks_generated(self):
        from pipeline.persona_synthesizer import PersonaSynthesizer

        profile = CleanedProfile(
            name="Test",
            role="CTO",
            company="Acme Corp",
        )
        sig = LinguisticSignature(
            technical_jargon=["kubernetes", "microservice"],
        )
        syn = PersonaSynthesizer()
        persona = syn.synthesize(profile, sig)

        assert len(persona.outreach_hooks) > 0
        assert persona.tone_mirroring_guide != ""

    def test_channel_tone_mapping(self):
        from pipeline.persona_synthesizer import PersonaSynthesizer

        profile = CleanedProfile(name="Test")
        sig = LinguisticSignature(
            tone=ToneClassification.CASUAL,
            emoji=EmojiProfile(style=IntensityLevel.HEAVY),
        )
        syn = PersonaSynthesizer()
        persona = syn.synthesize(profile, sig)

        ch = persona.communication.preferred_channel_tones
        assert "whatsapp" in ch
        assert ch["whatsapp"] == "casual"


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchemas:
    def test_persona_profile_requires_name(self):
        """PersonaProfile requires at least a name."""
        with pytest.raises(Exception):
            PersonaProfile()     # missing 'name'

    def test_persona_profile_valid(self):
        p = PersonaProfile(name="Test Person")
        assert p.name == "Test Person"
        assert p.seniority == "Professional"
        assert p.pipeline_version == "2.0"

    def test_persona_json_roundtrip(self):
        p = PersonaProfile(
            name="Test",
            role="Engineer",
            communication=CommunicationPreferences(
                tone=ToneClassification.CASUAL,
                formality_score=30.0,
            ),
        )
        j = p.model_dump(mode="json")
        assert j["name"] == "Test"
        assert j["communication"]["tone"] == "casual"
        assert j["communication"]["formality_score"] == 30.0

    def test_formality_score_bounds(self):
        """formality_score must be in [0, 100]."""
        with pytest.raises(Exception):
            CommunicationPreferences(formality_score=-1)
        with pytest.raises(Exception):
            CommunicationPreferences(formality_score=101)

    def test_text_sample_auto_char_count(self):
        s = TextSample(text="Hello, world!", platform="test")
        assert s.char_count == 13


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION — FULL PIPELINE (stages 1-3)
# ═══════════════════════════════════════════════════════════════════════════════

class TestFullPipeline:
    def test_end_to_end_with_scrape_results(self, mock_scrape_results):
        """Run stages 1→2→3 on realistic mock scrape data."""
        from pipeline.data_cleaner import DataCleaner
        from pipeline.linguistic_engine import LinguisticEngine
        from pipeline.persona_synthesizer import PersonaSynthesizer

        # Stage 1
        cleaned = DataCleaner().clean(mock_scrape_results)
        assert cleaned.name == "Arjun Mehta"
        assert len(cleaned.text_samples) > 0

        # Stage 2
        signature = LinguisticEngine().analyze(cleaned)
        assert 0 <= signature.formality_score <= 100
        assert signature.total_words > 0

        # Stage 3
        persona = PersonaSynthesizer().synthesize(cleaned, signature)
        assert isinstance(persona, PersonaProfile)
        assert persona.name == "Arjun Mehta"
        assert persona.seniority == "Senior"
        assert persona.tone_mirroring_guide != ""
        assert persona.pipeline_version == "2.0"

    def test_end_to_end_from_mock(self):
        """Run full pipeline from mock data generator."""
        from pipeline.runner import run_from_mock
        persona = run_from_mock(enable_chroma=False)

        assert isinstance(persona, PersonaProfile)
        assert persona.name != ""
        assert persona.is_mock is True
        assert persona.tone_mirroring_guide != ""

    def test_runner_with_scrape_results(self, mock_scrape_results):
        """Test the runner orchestrator."""
        from pipeline.runner import run_enhanced_pipeline
        result = run_enhanced_pipeline(mock_scrape_results, enable_chroma=False)

        assert "persona" in result
        assert "persona_json" in result
        assert "stages" in result
        assert result["stages"]["data_cleaning"]["status"] == "ok"
        assert result["stages"]["linguistic_fingerprinting"]["status"] == "ok"
        assert result["stages"]["persona_synthesis"]["status"] == "ok"

    def test_runner_empty_input_triggers_mock(self):
        """Empty scrape results should trigger mock fallback."""
        from pipeline.runner import run_enhanced_pipeline
        result = run_enhanced_pipeline([], enable_chroma=False)

        assert result["stages"]["data_cleaning"]["status"] == "fallback_mock"
        assert result["persona"].is_mock is True


# ═══════════════════════════════════════════════════════════════════════════════
# CHROMADB (optional — skipped if not installed)
# ═══════════════════════════════════════════════════════════════════════════════

class TestVectorStore:
    @pytest.fixture(autouse=True)
    def check_deps(self):
        try:
            import chromadb                  # noqa: F401
            import sentence_transformers     # noqa: F401
        except ImportError:
            pytest.skip("chromadb or sentence-transformers not installed")

    def test_upsert_and_count(self, tmp_path):
        from pipeline.vector_store import VectorStore
        store = VectorStore(persist_dir=str(tmp_path / "chroma_test"))
        persona = PersonaProfile(
            name="Test Person",
            role="Engineer",
            communication=CommunicationPreferences(
                tone=ToneClassification.PROFESSIONAL,
            ),
        )
        doc_id = store.upsert_persona(persona)
        assert doc_id.startswith("persona_test_person_")
        assert store.count() >= 1

    def test_similarity_search(self, tmp_path):
        from pipeline.vector_store import VectorStore
        store = VectorStore(persist_dir=str(tmp_path / "chroma_test2"))

        # Insert two different personas
        p1 = PersonaProfile(name="ML Engineer A", role="ML Engineer", technical_jargon=["pytorch", "transformers"])
        p2 = PersonaProfile(name="Marketing Lead B", role="Marketing Lead", professional_interests=["brand", "campaigns"])

        store.upsert_persona(p1)
        store.upsert_persona(p2)

        # Search — query with ML-related persona should find ML Engineer first
        query = PersonaProfile(name="Query", role="Data Scientist", technical_jargon=["ml", "pytorch"])
        results = store.find_similar(query, k=2)
        assert len(results) == 2
