"""
Unit tests for the SQLite database layer — uses a temp file DB.
"""

import json
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import database as db


# ── Use a temp file for each test ────────────────────────────────────────────

@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    """Use a temporary file-based SQLite for all tests."""
    test_db = tmp_path / "test_personas.db"
    monkeypatch.setattr(db, "DB_PATH", str(test_db))
    db.init_db()
    yield


# ── Tests ────────────────────────────────────────────────────────────────────

class TestDatabase:

    def test_init_db(self):
        """Schema should create all tables."""
        with db.get_db() as conn:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            table_names = {t["name"] for t in tables}
            assert "personas" in table_names
            assert "scraped_data" in table_names
            assert "linguistic_profiles" in table_names
            assert "social_proof" in table_names
            assert "messages" in table_names

    def test_upsert_persona_insert(self):
        """Should insert a new persona."""
        pid = db.upsert_persona(
            name="Jane Doe",
            role="CTO",
            company="TestCorp",
            tenure="3 years",
        )
        assert pid > 0

    def test_upsert_persona_update(self):
        """Should update existing persona on same name+company."""
        pid1 = db.upsert_persona(
            name="Jane Doe", role="CTO", company="TestCorp",
        )
        pid2 = db.upsert_persona(
            name="Jane Doe", role="VP Engineering", company="TestCorp",
        )
        assert pid1 == pid2  # Same persona updated

    def test_store_scrape(self):
        """Should store scraped data linked to persona."""
        pid = db.upsert_persona(name="John", role="Dev", company="Acme")
        db.store_scrape(pid, "github", {"repos": 10}, "some raw text")

        with db.get_db() as conn:
            row = conn.execute(
                "SELECT * FROM scraped_data WHERE persona_id = ?", (pid,)
            ).fetchone()
            assert row is not None
            assert row["platform"] == "github"
            assert "repos" in row["data_json"]

    def test_store_linguistic_profile(self):
        """Should store fingerprint data."""
        pid = db.upsert_persona(name="Test", role="PM", company="Corp")
        fp = {
            "formality_score": 72.5,
            "top_nouns": [["data", 15], ["team", 10]],
            "top_verbs": [["build", 8]],
            "top_adjectives": [["great", 5]],
            "tone_markers": {"casual_phrases": [], "emoji_usage": 0.01},
            "avg_sentence_length": 18.5,
            "emoji_usage": 0.01,
        }
        db.store_linguistic_profile(pid, fp)

        with db.get_db() as conn:
            row = conn.execute(
                "SELECT * FROM linguistic_profiles WHERE persona_id = ?", (pid,)
            ).fetchone()
            assert row is not None
            assert row["formality_score"] == 72.5

    def test_get_similar_personas(self):
        """Should find personas by role/company."""
        db.upsert_persona(name="Alice", role="CTO", company="StartupX")
        db.upsert_persona(name="Bob", role="CTO", company="StartupY")
        db.upsert_persona(name="Carol", role="Designer", company="StartupX")

        results = db.get_similar_personas(role="CTO")
        assert len(results) >= 2

        results = db.get_similar_personas(role="", company="StartupX")
        assert len(results) >= 2

    def test_store_and_get_proven_templates(self):
        """Should store message templates and retrieve by score."""
        pid = db.upsert_persona(name="Test", role="CTO", company="Corp")
        db.store_message_template(
            pid, "Hey {name}, noticed your work on...",
            "mutual_interest", ["python", "api"], success_score=0.85,
        )
        db.store_message_template(
            pid, "Generic cold email...",
            "generic", ["hello"], success_score=0.15,
        )

        templates = db.get_proven_templates(role="CTO", limit=1)
        assert len(templates) == 1
        assert templates[0]["success_score"] == 0.85

    def test_store_social_proof(self):
        """Should store and retrieve social proof records."""
        pid = db.upsert_persona(name="Test", role="Dev", company="Acme")
        db.store_social_proof(
            pid, "same_role", "linkedin",
            {"insight": "CTOs respond to tech discussions"},
            effectiveness=0.75,
        )

        proofs = db.get_social_proof_for_persona(pid)
        assert len(proofs) == 1
        assert proofs[0]["proof_type"] == "same_role"
        assert proofs[0]["effectiveness"] == 0.75
