"""
Stage 4 — ChromaDB Vector Store integration.

Persists PersonaProfile embeddings in a local, persistent ChromaDB collection.
Uses sentence-transformers/all-MiniLM-L6-v2 for CPU-friendly embeddings.

Provides:
    • upsert_persona  – embed and store a persona
    • find_similar     – semantic similarity search
    • get_by_id        – retrieve by document ID
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from pipeline.config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    EMBEDDING_MODEL,
    PIPELINE_VERSION,
    SIMILARITY_TOP_K,
)
from pipeline.schemas import (
    EmbeddingMetadata,
    PersonaProfile,
    SimilarMatch,
)

logger = logging.getLogger(__name__)

# ─── Lazy model / client handles ─────────────────────────────────────────────
_embedder = None
_chroma_client = None


def _get_embedder():
    """Lazy-load the sentence-transformers model (CPU-only)."""
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading embedding model: %s ...", EMBEDDING_MODEL)
            _embedder = SentenceTransformer(EMBEDDING_MODEL)
            logger.info("Embedding model loaded.")
        except ImportError:
            logger.error(
                "sentence-transformers not installed.  "
                "Run: pip install sentence-transformers"
            )
            raise
    return _embedder


def _get_chroma_client():
    """Lazy-init persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        try:
            import chromadb
            from chromadb.config import Settings

            _chroma_client = chromadb.Client(Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=CHROMA_PERSIST_DIR,
                anonymized_telemetry=False,
            ))
            logger.info("ChromaDB client initialised (persist_dir=%s)", CHROMA_PERSIST_DIR)
        except ImportError:
            logger.error("chromadb not installed.  Run: pip install chromadb")
            raise
        except Exception:
            # Newer ChromaDB versions use a different init API
            try:
                import chromadb
                _chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
                logger.info("ChromaDB PersistentClient initialised (path=%s)", CHROMA_PERSIST_DIR)
            except Exception as e:
                logger.error("Failed to create ChromaDB client: %s", e)
                raise
    return _chroma_client


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

class VectorStore:
    """Persistent ChromaDB-backed persona vector store."""

    def __init__(self, persist_dir: str = CHROMA_PERSIST_DIR):
        global CHROMA_PERSIST_DIR
        CHROMA_PERSIST_DIR = persist_dir        # override if custom
        self._client = _get_chroma_client()
        self._collection = self._client.get_or_create_collection(
            name=CHROMA_COLLECTION_NAME,
        )
        logger.info(
            "VectorStore ready — collection '%s', %d existing documents",
            CHROMA_COLLECTION_NAME,
            self._collection.count(),
        )

    # ── Upsert ───────────────────────────────────────────────────────────

    def upsert_persona(self, persona: PersonaProfile) -> str:
        """
        Embed and store (or update) a persona in ChromaDB.

        Returns the document ID.
        """
        doc_id = _make_doc_id(persona.name)
        embed_text = _build_embedding_text(persona)
        metadata = _build_metadata(persona)

        # Generate embedding
        embedder = _get_embedder()
        vector = embedder.encode(embed_text).tolist()

        self._collection.upsert(
            ids=[doc_id],
            embeddings=[vector],
            documents=[embed_text],
            metadatas=[metadata],
        )

        logger.info("Upserted persona '%s' as doc_id=%s", persona.name, doc_id)
        return doc_id

    # ── Similarity Search ────────────────────────────────────────────────

    def find_similar(
        self,
        persona: PersonaProfile,
        k: int = SIMILARITY_TOP_K,
    ) -> List[SimilarMatch]:
        """
        Find the k most similar personas in the collection.

        Parameters
        ----------
        persona : PersonaProfile to compare against
        k       : number of results

        Returns
        -------
        List[SimilarMatch]  sorted by ascending distance (closest first)
        """
        if self._collection.count() == 0:
            return []

        embed_text = _build_embedding_text(persona)
        embedder = _get_embedder()
        query_vec = embedder.encode(embed_text).tolist()

        results = self._collection.query(
            query_embeddings=[query_vec],
            n_results=min(k, self._collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        matches: List[SimilarMatch] = []
        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        for i, doc_id in enumerate(ids):
            meta_dict = metas[i] if i < len(metas) else {}
            matches.append(SimilarMatch(
                document_id=doc_id,
                persona_text=docs[i] if i < len(docs) else "",
                metadata=EmbeddingMetadata(**meta_dict),
                distance=dists[i] if i < len(dists) else 0.0,
            ))

        return matches

    # ── Get by ID ────────────────────────────────────────────────────────

    def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a stored persona document by its ID."""
        try:
            result = self._collection.get(
                ids=[doc_id],
                include=["documents", "metadatas"],
            )
            if result["ids"]:
                return {
                    "id": result["ids"][0],
                    "document": result["documents"][0] if result["documents"] else "",
                    "metadata": result["metadatas"][0] if result["metadatas"] else {},
                }
        except Exception as e:
            logger.warning("get_by_id failed for '%s': %s", doc_id, e)
        return None

    # ── Collection Stats ─────────────────────────────────────────────────

    def count(self) -> int:
        """Return the number of documents in the collection."""
        return self._collection.count()


# ═══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _make_doc_id(name: str) -> str:
    """Generate a deterministic document ID from the persona name."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:30]
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"persona_{slug}_{ts}"


def _build_embedding_text(persona: PersonaProfile) -> str:
    """
    Construct the composite signal string to be embedded.

    This is NOT raw scraped text — it's a semantically-rich summary
    that captures professional + behavioural signals for meaningful
    similarity search.
    """
    parts = []

    if persona.role:
        parts.append(f"{persona.role} at {persona.company}." if persona.company else persona.role + ".")
    if persona.industry:
        parts.append(f"Industry: {persona.industry}.")
    if persona.seniority:
        parts.append(f"Seniority: {persona.seniority}.")
    if persona.professional_interests:
        parts.append(f"Interests: {', '.join(persona.professional_interests[:10])}.")
    if persona.technical_jargon:
        parts.append(f"Jargon: {', '.join(persona.technical_jargon[:10])}.")
    if persona.pain_points:
        parts.append(f"Pain points: {', '.join(persona.pain_points[:5])}.")
    parts.append(
        f"Tone: {persona.communication.tone.value}, "
        f"Formality: {persona.communication.formality_score}/100."
    )

    return " ".join(parts)


def _build_metadata(persona: PersonaProfile) -> Dict[str, Any]:
    """Build the metadata dict for ChromaDB (strings/floats only)."""
    return EmbeddingMetadata(
        name=persona.name,
        role=persona.role,
        company=persona.company,
        seniority=persona.seniority,
        industry=persona.industry,
        tone=persona.communication.tone.value,
        formality_score=persona.communication.formality_score,
        language=persona.communication.language_hints,
        platforms=",".join(persona.platforms_scraped),
        generated_at=persona.generated_at.isoformat(),
        pipeline_version=persona.pipeline_version,
    ).model_dump()
