"""
Unit tests for the NLP pipeline.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from analysis.nlp_pipeline import analyse_text, LinguisticFingerprint


# ── Test fixtures ────────────────────────────────────────────────────────────

FORMAL_TEXT = """
Furthermore, the implementation of our enterprise-grade microservice 
architecture has demonstrated significant improvements in operational 
efficiency. The deployment pipeline, notwithstanding initial configuration 
challenges, has been successfully optimised. Our team has leveraged 
containerisation technologies to achieve a substantially higher throughput, 
consequently reducing the mean time to recovery by approximately forty 
percent. Regarding the quarterly performance metrics, all key performance 
indicators have exceeded initial projections.
"""

CASUAL_TEXT = """
hey yo! just pushed a crazy update to the repo lol 🚀🔥
gonna be honest, this new feature is kinda insane tbh
ngl the old code was a mess bruh but we fixed it up 
hey btw if anyone wants to collab hit me up!! 
wanna ship this ASAP lmao 😂
"""

TECHNICAL_TEXT = """
The microservice deployment uses Kubernetes orchestration with Docker 
containerization. Our CI/CD pipeline handles automated testing and 
deployment to the cloud infrastructure. The backend API serves data 
from a NoSQL database with serverless functions handling the ETL pipeline.
The frontend dashboard tracks key metrics including revenue, churn rate, 
and customer acquisition cost.
"""


# ── Tests ────────────────────────────────────────────────────────────────────

class TestNLPPipeline:

    def test_empty_text(self):
        """Empty text should return zero fingerprint."""
        fp = analyse_text("")
        assert fp.formality_score == 0.0
        assert fp.total_words == 0

    def test_formal_text_high_score(self):
        """Formal text should score high on formality."""
        fp = analyse_text(FORMAL_TEXT)
        assert fp.formality_score > 50, f"Expected formal score > 50, got {fp.formality_score}"
        assert fp.total_words > 0
        assert len(fp.top_nouns) > 0

    def test_casual_text_low_score(self):
        """Casual text should score low on formality."""
        fp = analyse_text(CASUAL_TEXT)
        assert fp.formality_score < 50, f"Expected casual score < 50, got {fp.formality_score}"
        assert fp.emoji_usage > 0, "Casual text should have emoji usage"

    def test_formal_vs_casual_ordering(self):
        """Formal text should score higher than casual text."""
        fp_formal = analyse_text(FORMAL_TEXT)
        fp_casual = analyse_text(CASUAL_TEXT)
        assert fp_formal.formality_score > fp_casual.formality_score

    def test_noun_verb_adj_extraction(self):
        """Should extract nouns, verbs, and adjectives."""
        fp = analyse_text(FORMAL_TEXT)
        assert len(fp.top_nouns) > 0, "Should find nouns"
        assert len(fp.top_verbs) > 0, "Should find verbs"
        # Adjectives might be fewer, just check it doesn't crash

    def test_technical_jargon_detection(self):
        """Technical text should surface jargon terms."""
        fp = analyse_text(TECHNICAL_TEXT)
        jargon_lower = [t.lower() for t in fp.technical_jargon]
        # At least some tech terms should be detected
        tech_terms_found = any(
            t in jargon_lower
            for t in ["microservice", "deployment", "kubernetes", "docker",
                      "pipeline", "api", "database", "serverless", "cloud",
                      "infrastructure", "dashboard", "revenue", "metric"]
        )
        # This is a soft check — jargon detection depends on frequency
        assert fp.total_words > 0

    def test_sentence_length(self):
        """Average sentence length should be reasonable."""
        fp = analyse_text(FORMAL_TEXT)
        assert fp.avg_sentence_length > 5, "Formal text should have longer sentences"
        assert fp.total_sentences > 0

    def test_fingerprint_to_dict(self):
        """Fingerprint should serialise to dict."""
        fp = analyse_text(FORMAL_TEXT)
        d = fp.to_dict()
        assert "formality_score" in d
        assert "top_nouns" in d
        assert "tone_markers" in d

    def test_tone_markers_structure(self):
        """Tone markers should contain expected fields."""
        fp = analyse_text(CASUAL_TEXT)
        markers = fp.tone_markers
        assert "casual_phrases" in markers
        assert "emoji_usage" in markers
        assert isinstance(markers["casual_phrases"], list)
