"""
Pydantic schemas — strict data contracts for every pipeline stage.

Models:
    TextSample        – tagged text chunk with platform provenance
    CleanedProfile    – normalized output of data cleaning
    EmojiProfile      – emoji usage analysis
    SlangProfile      – slang/internet-speak analysis
    HinglishProfile   – Hinglish/code-switch detection
    VerbosityProfile  – message length patterns
    ToneClassification – formal / professional / casual / mixed
    LinguisticSignature – complete fingerprint
    CommunicationPreferences – outreach-ready comm DNA
    PersonaProfile    – final production persona
    EmbeddingMetadata – ChromaDB metadata sidecar
    SimilarMatch      – similarity search result
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ─── Enums ────────────────────────────────────────────────────────────────────

class ToneClassification(str, Enum):
    FORMAL = "formal"
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    MIXED = "mixed"


class IntensityLevel(str, Enum):
    NONE = "none"
    MINIMAL = "minimal"
    MODERATE = "moderate"
    HEAVY = "heavy"


class BrevityPreference(str, Enum):
    CONCISE = "concise"
    MODERATE = "moderate"
    VERBOSE = "verbose"


# ─── Stage 1: Data Cleaning ──────────────────────────────────────────────────

class TextSample(BaseModel):
    """A single text chunk with platform provenance."""
    text: str
    platform: str
    source_type: str = ""       # bio, tweet, post, commit_message, etc.
    char_count: int = 0

    def model_post_init(self, __context: Any) -> None:
        if self.char_count == 0:
            self.char_count = len(self.text)


class CleanedProfile(BaseModel):
    """Normalized output of the data-cleaning stage."""
    # Identity (extracted with source priority)
    name: str = ""
    role: str = ""
    company: str = ""
    location: str = ""
    linkedin_url: str = ""
    twitter_handle: str = ""
    github_username: str = ""
    experiences: List[Dict[str, str]] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    about: str = ""

    # Tagged text samples ready for linguistic analysis
    text_samples: List[TextSample] = Field(default_factory=list)
    tone_samples: List[TextSample] = Field(default_factory=list)
    combined_text: str = ""
    total_chars: int = 0
    platforms_present: List[str] = Field(default_factory=list)
    language_hint: str = "en"

    # Raw structured data pass-through (for interest/engagement extraction)
    raw_platform_data: Dict[str, Dict] = Field(default_factory=dict)

    is_mock: bool = False


# ─── Stage 2: Linguistic Fingerprinting ──────────────────────────────────────

class EmojiProfile(BaseModel):
    density: float = 0.0
    count: int = 0
    unique_emojis: List[str] = Field(default_factory=list)
    style: IntensityLevel = IntensityLevel.NONE


class SlangProfile(BaseModel):
    density: float = 0.0
    count: int = 0
    detected_terms: List[str] = Field(default_factory=list)
    style: IntensityLevel = IntensityLevel.NONE


class HinglishProfile(BaseModel):
    detected: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    hindi_token_ratio: float = 0.0
    evidence: List[str] = Field(default_factory=list)


class VerbosityProfile(BaseModel):
    avg_message_length: float = 0.0
    max_message_length: int = 0
    brevity_preference: BrevityPreference = BrevityPreference.MODERATE


class LinguisticSignature(BaseModel):
    """Complete linguistic fingerprint — the output of Stage 2."""
    formality_score: float = Field(default=50.0, ge=0.0, le=100.0)
    tone: ToneClassification = ToneClassification.PROFESSIONAL

    # Sub-profiles
    emoji: EmojiProfile = Field(default_factory=EmojiProfile)
    slang: SlangProfile = Field(default_factory=SlangProfile)
    hinglish: HinglishProfile = Field(default_factory=HinglishProfile)
    verbosity: VerbosityProfile = Field(default_factory=VerbosityProfile)

    # Token-level features
    top_nouns: List[str] = Field(default_factory=list)
    top_verbs: List[str] = Field(default_factory=list)
    top_adjectives: List[str] = Field(default_factory=list)
    technical_jargon: List[str] = Field(default_factory=list)

    # Raw metrics
    avg_sentence_length: float = 0.0
    total_words: int = 0
    total_sentences: int = 0

    # Tone markers pass-through (casual phrases, formal phrases, etc.)
    tone_markers: Dict[str, Any] = Field(default_factory=dict)


# ─── Stage 3: Persona Synthesis ──────────────────────────────────────────────

class CommunicationPreferences(BaseModel):
    tone: ToneClassification = ToneClassification.PROFESSIONAL
    formality_score: float = Field(default=50.0, ge=0.0, le=100.0)
    emoji_style: IntensityLevel = IntensityLevel.NONE
    slang_style: IntensityLevel = IntensityLevel.NONE
    brevity_preference: BrevityPreference = BrevityPreference.MODERATE
    avg_sentence_length: float = 0.0
    language_hints: str = "en"
    hinglish_detected: bool = False
    preferred_channel_tones: Dict[str, str] = Field(
        default_factory=dict,
        description="Channel → suggested tone, e.g. {'whatsapp': 'casual'}",
    )


class PersonaProfile(BaseModel):
    """Production-ready persona schema — the final pipeline output."""

    # ── Identity
    name: str
    role: str = ""
    company: str = ""
    seniority: str = Field(
        default="Professional",
        description="Executive / Senior / Professional / Junior / Student",
    )
    industry: str = ""
    location: str = ""
    
    # ── High-Fidelity Data (Added)
    skills: List[str] = Field(default_factory=list, description="Extracted technical skills")
    about: str = Field(default="", description="Cleaned bio/about section")

    # ── Platform Handles
    linkedin_url: str = ""
    twitter_handle: str = ""
    github_username: str = ""

    # ── Experience History
    experience_summary: List[Dict[str, str]] = Field(default_factory=list)

    # ── Communication DNA
    communication: CommunicationPreferences = Field(
        default_factory=CommunicationPreferences,
    )

    # ── Interests & Pain Points
    professional_interests: List[str] = Field(default_factory=list)
    personal_interests: List[str] = Field(default_factory=list)
    pain_points: List[str] = Field(default_factory=list)
    technical_jargon: List[str] = Field(default_factory=list)

    # ── Engagement Signals
    preferred_platforms: List[str] = Field(default_factory=list)
    activity_level: Dict[str, str] = Field(default_factory=dict)
    response_patterns: List[str] = Field(default_factory=list)

    # ── Outreach Hints (for downstream LLM)
    outreach_hooks: List[str] = Field(
        default_factory=list,
        description="Verified conversation starters",
    )
    tone_mirroring_guide: str = Field(
        default="",
        description="Natural-language instruction for LLM tone matching",
    )

    # ── Metadata
    platforms_scraped: List[str] = Field(default_factory=list)
    corpus_char_count: int = 0
    is_mock: bool = False
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    pipeline_version: str = "2.1"

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ─── Stage 4: ChromaDB Sidecar ──────────────────────────────────────────────

class EmbeddingMetadata(BaseModel):
    """Metadata stored alongside vectors in ChromaDB."""
    name: str
    role: str = ""
    company: str = ""
    seniority: str = ""
    industry: str = ""
    tone: str = "professional"
    formality_score: float = 50.0
    language: str = "en"
    platforms: str = ""           # comma-separated, ChromaDB wants str
    generated_at: str = ""
    pipeline_version: str = "2.0"


class SimilarMatch(BaseModel):
    """Result from a ChromaDB similarity search."""
    document_id: str
    persona_text: str
    metadata: EmbeddingMetadata
    distance: float = 0.0
