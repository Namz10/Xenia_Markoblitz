"""
NLP Pipeline — Linguistic fingerprinting using spaCy and NLTK.

Produces:
- Top N nouns, verbs, adjectives (POS-tagged via spaCy)
- Formality score (0-100)
- Casual/formal/technical markers
- Emoji usage ratio
- Average sentence length
"""

import logging
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Tuple

from config import (
    CASUAL_MARKERS,
    FORMAL_MARKERS,
    SPACY_MODEL,
    TOP_ADJECTIVES,
    TOP_NOUNS,
    TOP_VERBS,
)

logger = logging.getLogger(__name__)

# ─── Lazy model loading ──────────────────────────────────────────────────────
_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load(SPACY_MODEL)
        except OSError:
            logger.error(
                f"spaCy model '{SPACY_MODEL}' not found. "
                f"Run: python -m spacy download {SPACY_MODEL}"
            )
            raise
    return _nlp


def _ensure_nltk():
    """Download NLTK data if not present."""
    import nltk
    for resource in ["punkt", "punkt_tab", "averaged_perceptron_tagger", "stopwords"]:
        try:
            nltk.data.find(f"tokenizers/{resource}" if "punkt" in resource else f"taggers/{resource}" if "tagger" in resource else f"corpora/{resource}")
        except LookupError:
            nltk.download(resource, quiet=True)


# ─── Dataclass ────────────────────────────────────────────────────────────────

@dataclass
class LinguisticFingerprint:
    formality_score: float = 0.0        # 0 (casual) – 100 (formal)
    top_nouns: List[Tuple[str, int]] = field(default_factory=list)
    top_verbs: List[Tuple[str, int]] = field(default_factory=list)
    top_adjectives: List[Tuple[str, int]] = field(default_factory=list)
    tone_markers: Dict[str, Any] = field(default_factory=dict)
    avg_sentence_length: float = 0.0
    emoji_usage: float = 0.0            # ratio: emoji_count / total_words
    total_words: int = 0
    total_sentences: int = 0
    technical_jargon: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)


# ─── Emoji regex ──────────────────────────────────────────────────────────────

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001F900-\U0001F9FF"  # supplemental
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "]+",
    flags=re.UNICODE,
)


# ─── Main analysis function ──────────────────────────────────────────────────

def analyse_text(text: str) -> LinguisticFingerprint:
    """
    Run the full NLP pipeline on a text corpus.
    Returns a LinguisticFingerprint with all extracted features.
    """
    if not text or not text.strip():
        return LinguisticFingerprint()

    nlp = _get_nlp()
    _ensure_nltk()
    from nltk.tokenize import sent_tokenize

    # ── spaCy processing ─────────────────────────────────────────────────
    # Process in chunks to handle large texts
    max_chars = 100_000
    doc = nlp(text[:max_chars])

    nouns = Counter()
    verbs = Counter()
    adjectives = Counter()
    all_words = []

    for token in doc:
        if token.is_stop or token.is_punct or token.is_space:
            continue
        lemma = token.lemma_.lower().strip()
        if len(lemma) < 2:
            continue

        all_words.append(lemma)

        if token.pos_ == "NOUN":
            nouns[lemma] += 1
        elif token.pos_ == "VERB":
            verbs[lemma] += 1
        elif token.pos_ == "ADJ":
            adjectives[lemma] += 1

    # ── Sentence analysis (NLTK) ─────────────────────────────────────────
    sentences = sent_tokenize(text[:max_chars])
    sentence_lengths = [len(s.split()) for s in sentences]
    avg_sentence_length = (
        sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
    )

    # ── Formality scoring ────────────────────────────────────────────────
    text_lower = text.lower()
    words_set = set(all_words)

    formal_hits = len(words_set & FORMAL_MARKERS)
    casual_hits = len(words_set & CASUAL_MARKERS)

    # Sentence length factor (longer = more formal)
    length_factor = min(avg_sentence_length / 25.0, 1.0) * 30

    # Marker ratio factor
    total_hits = formal_hits + casual_hits
    if total_hits > 0:
        marker_factor = (formal_hits / total_hits) * 40
    else:
        marker_factor = 20  # neutral

    # Contraction penalty
    contraction_count = len(re.findall(r"\b\w+n't\b|\b\w+'re\b|\b\w+'ve\b|\b\w+'ll\b|\b\w+'d\b", text_lower))
    contraction_penalty = min(contraction_count * 2, 15)

    # Exclamation / question density
    excl_count = text.count("!")
    excl_penalty = min(excl_count * 1.5, 10)

    formality_score = max(0, min(100,
        length_factor + marker_factor + 15 - contraction_penalty - excl_penalty
    ))

    # ── Emoji analysis ───────────────────────────────────────────────────
    emoji_matches = EMOJI_PATTERN.findall(text)
    emoji_count = sum(len(m) for m in emoji_matches)
    emoji_ratio = emoji_count / max(len(all_words), 1)

    # ── Technical jargon ─────────────────────────────────────────────────
    tech_terms = _extract_technical_jargon(all_words, nouns)

    # ── Tone markers ─────────────────────────────────────────────────────
    casual_phrases_found = [w for w in all_words if w in CASUAL_MARKERS]
    formal_phrases_found = [w for w in all_words if w in FORMAL_MARKERS]

    tone_markers = {
        "casual_phrases": list(set(casual_phrases_found)),
        "formal_phrases": list(set(formal_phrases_found)),
        "technical_jargon": tech_terms,
        "emoji_usage": round(emoji_ratio, 4),
        "contraction_count": contraction_count,
        "exclamation_count": excl_count,
    }

    return LinguisticFingerprint(
        formality_score=round(formality_score, 1),
        top_nouns=nouns.most_common(TOP_NOUNS),
        top_verbs=verbs.most_common(TOP_VERBS),
        top_adjectives=adjectives.most_common(TOP_ADJECTIVES),
        tone_markers=tone_markers,
        avg_sentence_length=round(avg_sentence_length, 1),
        emoji_usage=round(emoji_ratio, 4),
        total_words=len(all_words),
        total_sentences=len(sentences),
        technical_jargon=tech_terms,
    )


# ─── Technical jargon extraction ─────────────────────────────────────────────

TECH_DOMAINS = {
    "software": {
        "api", "sdk", "microservice", "kubernetes", "docker", "ci", "cd",
        "deployment", "devops", "cloud", "saas", "paas", "infrastructure",
        "backend", "frontend", "fullstack", "database", "sql", "nosql",
        "serverless", "containerization", "orchestration", "pipeline",
        "repository", "commit", "branch", "merge", "pull", "request",
        "agile", "scrum", "sprint", "kanban", "jira", "confluence",
    },
    "data_science": {
        "model", "training", "inference", "dataset", "feature", "embedding",
        "transformer", "neural", "network", "machine", "learning", "deep",
        "nlp", "cv", "reinforcement", "supervised", "unsupervised",
        "classification", "regression", "clustering", "dimensionality",
    },
    "business": {
        "revenue", "arr", "mrr", "churn", "cac", "ltv", "pipeline",
        "funnel", "conversion", "retention", "engagement", "acquisition",
        "roi", "kpi", "okr", "metric", "dashboard", "analytics",
        "stakeholder", "roadmap", "strategy", "quarterly", "fiscal",
    },
}


def _extract_technical_jargon(words: List[str], nouns: Counter) -> List[str]:
    """Identify domain-specific jargon from the word list."""
    jargon = []
    all_tech = set()
    for domain_terms in TECH_DOMAINS.values():
        all_tech |= domain_terms

    for word, count in nouns.most_common(50):
        if word in all_tech and count >= 2:
            jargon.append(word)

    return jargon[:15]
