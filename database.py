"""
SQLite database layer for persona storage, social proof intel,
and knowledge-base queries.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import DB_PATH


# ─── Schema ───────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS personas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT,
    role            TEXT,
    company         TEXT,
    tenure          TEXT,
    linkedin_url    TEXT,
    twitter_handle  TEXT,
    github_username TEXT,
    profile_json    TEXT,      -- full synthesized persona JSON
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS scraped_data (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    persona_id  INTEGER REFERENCES personas(id),
    platform    TEXT NOT NULL,   -- 'github', 'twitter', 'linkedin', 'company'
    data_json   TEXT NOT NULL,
    raw_text    TEXT,
    scraped_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS linguistic_profiles (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    persona_id          INTEGER UNIQUE REFERENCES personas(id),
    formality_score     REAL,
    top_nouns           TEXT,    -- JSON array
    top_verbs           TEXT,    -- JSON array
    top_adjectives      TEXT,   -- JSON array
    tone_markers        TEXT,   -- JSON object
    avg_sentence_length REAL,
    emoji_usage         REAL,   -- ratio 0-1
    fingerprint_json    TEXT,   -- full fingerprint
    created_at          TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS social_proof (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    persona_id      INTEGER REFERENCES personas(id),
    proof_type      TEXT NOT NULL,  -- 'same_person', 'same_org', 'same_role'
    source_platform TEXT,
    evidence        TEXT,           -- JSON: approaches, patterns, angles
    effectiveness   REAL,           -- 0-1 score
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    persona_id      INTEGER REFERENCES personas(id),
    template_text   TEXT NOT NULL,
    framework_type  TEXT,           -- 'pain_point', 'social_proof', 'mutual_interest'
    success_score   REAL DEFAULT 0, -- 0-1, user-updated
    vocabulary_index TEXT,          -- JSON: key terms used
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_personas_role ON personas(role);
CREATE INDEX IF NOT EXISTS idx_personas_company ON personas(company);
CREATE INDEX IF NOT EXISTS idx_scraped_platform ON scraped_data(platform);
CREATE INDEX IF NOT EXISTS idx_social_proof_type ON social_proof(proof_type);
CREATE INDEX IF NOT EXISTS idx_messages_score ON messages(success_score DESC);

CREATE TABLE IF NOT EXISTS generated_messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    persona_id   INTEGER REFERENCES personas(id),
    channel      TEXT NOT NULL,       -- 'email', 'linkedin', 'whatsapp'
    subject      TEXT DEFAULT '',     -- email subject line (empty for DMs)
    body         TEXT NOT NULL,
    model        TEXT DEFAULT '',     -- 'llama3:8b' or model identifier
    temperature  REAL DEFAULT 0.7,
    word_count   INTEGER DEFAULT 0,
    generated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_generated_channel ON generated_messages(channel);
CREATE INDEX IF NOT EXISTS idx_generated_persona ON generated_messages(persona_id);
"""


# ─── Connection Manager ──────────────────────────────────────────────────────

@contextmanager
def get_db():
    """Yield a SQLite connection with WAL mode and foreign keys enabled."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables and indexes."""
    with get_db() as conn:
        conn.executescript(SCHEMA_SQL)


# ─── Persona CRUD ────────────────────────────────────────────────────────────

def upsert_persona(
    name: str,
    role: str,
    company: str,
    tenure: str = "",
    linkedin_url: str = "",
    twitter_handle: str = "",
    github_username: str = "",
    profile_json: str = "",
) -> int:
    """Insert or update a persona. Returns the persona_id."""
    with get_db() as conn:
        # Check for existing persona by name + company
        row = conn.execute(
            "SELECT id FROM personas WHERE name = ? AND company = ?",
            (name, company),
        ).fetchone()

        now = datetime.utcnow().isoformat()

        if row:
            conn.execute(
                """UPDATE personas SET role=?, tenure=?, linkedin_url=?,
                   twitter_handle=?, github_username=?, profile_json=?,
                   updated_at=? WHERE id=?""",
                (role, tenure, linkedin_url, twitter_handle,
                 github_username, profile_json, now, row["id"]),
            )
            return row["id"]
        else:
            cur = conn.execute(
                """INSERT INTO personas
                   (name, role, company, tenure, linkedin_url,
                    twitter_handle, github_username, profile_json, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (name, role, company, tenure, linkedin_url,
                 twitter_handle, github_username, profile_json, now, now),
            )
            return cur.lastrowid


def store_scrape(persona_id: int, platform: str, data: Dict, raw_text: str = ""):
    """Store raw scraped data for a persona."""
    with get_db() as conn:
        conn.execute(
            "INSERT INTO scraped_data (persona_id, platform, data_json, raw_text) VALUES (?,?,?,?)",
            (persona_id, platform, json.dumps(data, default=str), raw_text),
        )


def store_linguistic_profile(persona_id: int, fingerprint: Dict):
    """Store or replace the linguistic profile for a persona."""
    with get_db() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO linguistic_profiles
               (persona_id, formality_score, top_nouns, top_verbs, top_adjectives,
                tone_markers, avg_sentence_length, emoji_usage, fingerprint_json)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                persona_id,
                fingerprint.get("formality_score", 0),
                json.dumps(fingerprint.get("top_nouns", [])),
                json.dumps(fingerprint.get("top_verbs", [])),
                json.dumps(fingerprint.get("top_adjectives", [])),
                json.dumps(fingerprint.get("tone_markers", {})),
                fingerprint.get("avg_sentence_length", 0),
                fingerprint.get("emoji_usage", 0),
                json.dumps(fingerprint, default=str),
            ),
        )


def store_social_proof(
    persona_id: int, proof_type: str, source_platform: str,
    evidence: Dict, effectiveness: float = 0.0
):
    """Store a social proof record."""
    with get_db() as conn:
        conn.execute(
            """INSERT INTO social_proof
               (persona_id, proof_type, source_platform, evidence, effectiveness)
               VALUES (?,?,?,?,?)""",
            (persona_id, proof_type, source_platform,
             json.dumps(evidence, default=str), effectiveness),
        )


def store_message_template(
    persona_id: int, template_text: str, framework_type: str,
    vocabulary_index: List[str], success_score: float = 0.0
):
    """Store a message template with vocabulary index."""
    with get_db() as conn:
        conn.execute(
            """INSERT INTO messages
               (persona_id, template_text, framework_type, success_score, vocabulary_index)
               VALUES (?,?,?,?,?)""",
            (persona_id, template_text, framework_type,
             success_score, json.dumps(vocabulary_index)),
        )


# ─── Knowledge Base Queries ──────────────────────────────────────────────────

def get_similar_personas(role: str, company: str = "", limit: int = 10) -> List[Dict]:
    """Find personas with the same/similar role or company."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT id, name, role, company, profile_json
               FROM personas
               WHERE role LIKE ? OR company LIKE ?
               ORDER BY updated_at DESC
               LIMIT ?""",
            (f"%{role}%", f"%{company}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_proven_templates(role: str = "", company: str = "", limit: int = 3) -> List[Dict]:
    """Return top-scoring message templates matching role/company criteria."""
    with get_db() as conn:
        conditions = []
        params = []

        if role:
            conditions.append("p.role LIKE ?")
            params.append(f"%{role}%")
        if company:
            conditions.append("p.company LIKE ?")
            params.append(f"%{company}%")

        where = " AND ".join(conditions) if conditions else "1=1"
        params.append(limit)

        rows = conn.execute(
            f"""SELECT m.template_text, m.framework_type, m.success_score,
                       m.vocabulary_index, p.role, p.company
                FROM messages m
                JOIN personas p ON m.persona_id = p.id
                WHERE {where}
                ORDER BY m.success_score DESC
                LIMIT ?""",
            params,
        ).fetchall()
        return [dict(r) for r in rows]


def get_social_proof_for_persona(persona_id: int) -> List[Dict]:
    """Retrieve all social proof records for a persona."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM social_proof WHERE persona_id = ? ORDER BY effectiveness DESC",
            (persona_id,),
        ).fetchall()
        return [dict(r) for r in rows]
