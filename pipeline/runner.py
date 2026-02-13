"""
Pipeline Runner — orchestrates all 4 stages.

Bridges the existing scraper outputs into the new pipeline:
    Stage 1 → DataCleaner       → CleanedProfile
    Stage 2 → LinguisticEngine  → LinguisticSignature
    Stage 3 → PersonaSynthesizer → PersonaProfile
    Stage 4 → VectorStore (opt) → ChromaDB document ID

Does NOT modify main.py or any existing code — meant to be called
alongside or after the existing pipeline.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from pipeline.data_cleaner import DataCleaner
from pipeline.linguistic_engine import LinguisticEngine
from pipeline.mock_data import generate_mock_profile
from pipeline.persona_synthesizer import PersonaSynthesizer
from pipeline.schemas import PersonaProfile

logger = logging.getLogger(__name__)


def run_enhanced_pipeline(
    scrape_results: List[Dict[str, Any]],
    *,
    enable_chroma: bool = True,
) -> Dict[str, Any]:
    """
    End-to-end enhanced pipeline execution.

    Parameters
    ----------
    scrape_results : list of dicts from existing scrapers
        Each dict: {platform, data, raw_text, metadata, success}
    enable_chroma : bool
        If True, persist to ChromaDB (requires sentence-transformers + chromadb)

    Returns
    -------
    dict with keys:
        persona     → PersonaProfile (Pydantic model)
        persona_json → dict (JSON-serialisable)
        vector_id   → str or None
        stages      → dict of per-stage diagnostics
    """
    stages: Dict[str, Any] = {}

    # ── Stage 1: Data Cleaning ───────────────────────────────────────────
    logger.info("▶ Stage 1: Data Cleaning & Normalisation")
    cleaner = DataCleaner()
    cleaned = cleaner.clean(scrape_results)

    if not cleaned.text_samples and not cleaned.name:
        logger.warning("Stage 1 produced empty profile — activating mock fallback")
        cleaned = generate_mock_profile()
        stages["data_cleaning"] = {"status": "fallback_mock", "samples": 0}
    else:
        stages["data_cleaning"] = {
            "status": "ok",
            "samples": len(cleaned.text_samples),
            "platforms": cleaned.platforms_present,
            "total_chars": cleaned.total_chars,
        }

    # ── Stage 2: Linguistic Fingerprinting ───────────────────────────────
    logger.info("▶ Stage 2: Linguistic Fingerprinting")
    engine = LinguisticEngine()
    signature = engine.analyze(cleaned)

    stages["linguistic_fingerprinting"] = {
        "status": "ok",
        "formality_score": signature.formality_score,
        "tone": signature.tone.value,
        "emoji_style": signature.emoji.style.value,
        "slang_style": signature.slang.style.value,
        "hinglish_detected": signature.hinglish.detected,
        "total_words": signature.total_words,
    }

    # ── Stage 3: Persona Synthesis ───────────────────────────────────────
    logger.info("▶ Stage 3: Persona Synthesis")
    synthesizer = PersonaSynthesizer()
    persona = synthesizer.synthesize(cleaned, signature)

    stages["persona_synthesis"] = {
        "status": "ok",
        "seniority": persona.seniority,
        "industry": persona.industry,
        "outreach_hooks": len(persona.outreach_hooks),
    }

    # ── Stage 4: ChromaDB Embedding (optional) ──────────────────────────
    vector_id: Optional[str] = None

    if enable_chroma:
        logger.info("▶ Stage 4: ChromaDB Embedding")
        try:
            from pipeline.vector_store import VectorStore

            store = VectorStore()
            vector_id = store.upsert_persona(persona)
            similar_count = store.count()

            stages["vector_store"] = {
                "status": "ok",
                "vector_id": vector_id,
                "collection_size": similar_count,
            }
        except ImportError as e:
            logger.warning(
                "ChromaDB / sentence-transformers not available — skipping. %s", e,
            )
            stages["vector_store"] = {"status": "skipped", "reason": str(e)}
        except Exception as e:
            logger.error("ChromaDB upsert failed: %s", e)
            stages["vector_store"] = {"status": "error", "reason": str(e)}
    else:
        stages["vector_store"] = {"status": "disabled"}

    logger.info("✔ Pipeline complete — persona: %s (%s)", persona.name, persona.seniority)

    return {
        "persona": persona,
        "persona_json": persona.model_dump(mode="json"),
        "vector_id": vector_id,
        "stages": stages,
    }


def run_from_mock(*, enable_chroma: bool = False) -> PersonaProfile:
    """
    Run the full pipeline using mock data (for demo / testing).

    Returns a validated PersonaProfile without needing any scrapers.
    """
    logger.info("Running pipeline from mock data...")

    cleaned = generate_mock_profile()
    engine = LinguisticEngine()
    signature = engine.analyze(cleaned)

    synthesizer = PersonaSynthesizer()
    persona = synthesizer.synthesize(cleaned, signature)

    if enable_chroma:
        try:
            from pipeline.vector_store import VectorStore
            store = VectorStore()
            store.upsert_persona(persona)
        except Exception as e:
            logger.warning("ChromaDB skipped in mock run: %s", e)

    return persona
