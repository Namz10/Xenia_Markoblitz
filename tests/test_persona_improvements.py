"""
Quick test for identity extraction and topic synthesis improvements.
Run with: python -m pytest tests/test_persona_improvements.py -v
"""

import pytest
from analysis.identity_extractor import extract_identity
from analysis.topic_synthesis import filter_low_signal_tokens, synthesize_topics


class TestIdentityExtraction:
    """Test heuristic role/company extraction from LinkedIn text."""
    
    def test_extract_founder_at_company(self):
        text = "Founder at DeepLearning.AI | AI Research"
        role, company = extract_identity(text)
        assert role == "Founder"
        assert company == "DeepLearning.AI"
    
    def test_extract_ceo_of_company(self):
        text = "CEO of OpenAI | Working on AGI"
        role, company = extract_identity(text)
        assert role == "CEO"
        assert company == "OpenAI"
    
    def test_extract_engineer_at_company(self):
        text = "Machine Learning Engineer @ Google"
        role, company = extract_identity(text)
        assert role == "Machine Learning Engineer"
        assert company == "Google"
    
    def test_extract_role_keyword_only(self):
        text = "Researcher working on deep learning systems"
        role, company = extract_identity(text)
        assert role == "Researcher"
        assert company is None
    
    def test_no_extraction(self):
        text = "AI enthusiast and learner"
        role, company = extract_identity(text)
        assert role is None
        assert company is None


class TestTopicSynthesis:
    """Test low-signal filtering and topic synthesis."""
    
    def test_filter_html_css_javascript(self):
        tokens = ["Python", "HTML", "CSS", "JavaScript", "Rust"]
        filtered = filter_low_signal_tokens(tokens)
        assert "Python" in filtered
        assert "Rust" in filtered
        assert "HTML" not in filtered
        assert "CSS" not in filtered
        assert "JavaScript" not in filtered
    
    def test_synthesize_ml_topics(self):
        tokens = ["Python", "training", "dataset", "transformer"]
        topics = synthesize_topics(tokens)
        assert "machine learning" in topics
        assert "deep learning" in topics
        assert "python" in topics
    
    def test_synthesize_no_html_css(self):
        """Critical: HTML/CSS should not appear in synthesized topics."""
        tokens = ["HTML", "CSS", "JavaScript"]
        filtered = filter_low_signal_tokens(tokens)
        topics = synthesize_topics(filtered)
        # All filtered, should have no topics
        assert len(topics) == 0
    
    def test_synthesize_ai_research(self):
        tokens = ["Python", "Jupyter Notebook", "PyTorch"]
        topics = synthesize_topics(tokens)
        assert "AI research" in topics or "deep learning" in topics
        assert "python" in topics


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
