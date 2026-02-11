"""
Deduplication & Corpus Aggregation — builds a platform-tagged, deduplicated
text corpus from all scraper outputs for NLP analysis.
"""

import hashlib
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set

logger = logging.getLogger(__name__)


@dataclass
class CorpusEntry:
    """A single text chunk with platform provenance."""
    text: str
    platform: str
    source_type: str = ""       # 'bio', 'post', 'tweet', 'repo_desc', etc.
    hash: str = ""

    def __post_init__(self):
        if not self.hash:
            self.hash = hashlib.md5(self.text.encode()).hexdigest()


@dataclass
class AggregatedCorpus:
    """Deduplicated, tagged text corpus ready for NLP."""
    entries: List[CorpusEntry] = field(default_factory=list)
    platform_texts: Dict[str, str] = field(default_factory=dict)
    combined_text: str = ""
    total_chars: int = 0
    total_entries: int = 0
    dedup_removed: int = 0


# ─── Boilerplate patterns to strip ───────────────────────────────────────────

BOILERPLATE_PATTERNS = [
    re.compile(r"cookie|privacy policy|terms of (service|use)", re.I),
    re.compile(r"subscribe|newsletter|sign up|log in|join now", re.I),
    re.compile(r"©\s*\d{4}|all rights reserved", re.I),
    re.compile(r"^(home|about|contact|faq|help|menu|navigation)\s*$", re.I | re.M),
    re.compile(r"loading\.\.\.|please wait", re.I),
]

NOISE_THRESHOLD = 10  # minimum chars for a useful text chunk


def is_boilerplate(text: str) -> bool:
    """Check if text is likely boilerplate/navigation noise."""
    if len(text.strip()) < NOISE_THRESHOLD:
        return True
    return any(pattern.search(text) for pattern in BOILERPLATE_PATTERNS)


# ─── Text cleaning ───────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """Clean a text chunk: normalize whitespace, strip URLs, etc."""
    # Remove URLs
    text = re.sub(r"https?://\S+", "", text)
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()
    # Remove repeated punctuation
    text = re.sub(r"([!?.]){3,}", r"\1\1", text)
    return text


# ─── Main aggregation function ───────────────────────────────────────────────

def build_corpus(scrape_results: List[Dict]) -> AggregatedCorpus:
    """
    Build a deduplicated corpus from scraper outputs.

    Each `scrape_result` should have:
      - platform: str
      - raw_text: str
      - data: dict (platform-specific structured data)
    """
    corpus = AggregatedCorpus()
    seen_hashes: Set[str] = set()
    platform_chunks: Dict[str, List[str]] = {}

    for result in scrape_results:
        platform = result.get("platform", "unknown")
        raw_text = result.get("raw_text", "")
        data = result.get("data", {})

        # Split raw text into chunks (by paragraph / double newline)
        chunks = _split_into_chunks(raw_text)

        # Also extract text from structured data
        structured_chunks = _extract_from_data(data, platform)
        chunks.extend(structured_chunks)

        for chunk_text, source_type in chunks:
            cleaned = clean_text(chunk_text)
            if not cleaned or is_boilerplate(cleaned):
                corpus.dedup_removed += 1
                continue

            entry = CorpusEntry(
                text=cleaned,
                platform=platform,
                source_type=source_type,
            )

            # Dedup by hash
            if entry.hash in seen_hashes:
                corpus.dedup_removed += 1
                continue

            seen_hashes.add(entry.hash)
            corpus.entries.append(entry)

            # Platform-specific aggregation
            if platform not in platform_chunks:
                platform_chunks[platform] = []
            platform_chunks[platform].append(cleaned)

    # Build aggregated outputs
    corpus.platform_texts = {
        p: "\n".join(texts) for p, texts in platform_chunks.items()
    }
    corpus.combined_text = "\n".join(e.text for e in corpus.entries)
    corpus.total_chars = len(corpus.combined_text)
    corpus.total_entries = len(corpus.entries)

    return corpus


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _split_into_chunks(text: str) -> List[tuple]:
    """Split text into paragraph-level chunks."""
    if not text:
        return []

    paragraphs = re.split(r"\n{2,}", text)
    result = []
    for para in paragraphs:
        para = para.strip()
        if para:
            result.append((para, "raw"))

    # If no double-newlines, split by single newlines
    if not result and text.strip():
        for line in text.strip().split("\n"):
            line = line.strip()
            if line:
                result.append((line, "raw"))

    return result


def _extract_from_data(data: Dict, platform: str) -> List[tuple]:
    """Extract additional text chunks from structured data fields."""
    chunks = []

    if platform == "github":
        profile = data.get("profile", {})
        if profile.get("bio"):
            chunks.append((profile["bio"], "bio"))
        for repo in data.get("top_repos", []):
            desc = repo.get("description", "")
            if desc:
                chunks.append((desc, "repo_description"))
        for commit in data.get("recent_commits", []):
            msg = commit.get("message", "")
            if msg:
                chunks.append((msg, "commit_message"))

    elif platform == "twitter":
        profile = data.get("profile", {})
        if profile.get("bio"):
            chunks.append((profile["bio"], "bio"))
        for tweet in data.get("tweets", []):
            text = tweet.get("text", "")
            if text:
                chunks.append((text, "tweet"))

    elif platform == "linkedin":
        profile = data.get("profile", {})
        if profile.get("headline"):
            chunks.append((profile["headline"], "headline"))
        if profile.get("about"):
            chunks.append((profile["about"], "about"))
        for exp in data.get("experience", []):
            desc = exp.get("description", "")
            if desc:
                chunks.append((desc, "experience"))
        for post in data.get("recent_posts", []):
            text = post.get("text", "")
            if text:
                chunks.append((text, "post"))

    elif platform == "company":
        for result in data.get("search_results", []):
            snippet = result.get("snippet", "")
            if snippet:
                chunks.append((snippet, "news_snippet"))
        website = data.get("website_info", {})
        if website.get("description"):
            chunks.append((website["description"], "company_description"))
        if website.get("about_text"):
            chunks.append((website["about_text"], "company_about"))

    return chunks
