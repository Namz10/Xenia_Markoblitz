"""
Stage 2 — Linguistic Fingerprinting Engine.

Produces a rich LinguisticSignature from a CleanedProfile:
    • Multi-signal formality scoring
    • Emoji profiling (unicodedata + regex)
    • Slang density analysis (configurable lexicon)
    • Hinglish / code-switch detection (3-layer heuristic)
    • Verbosity analysis
    • Composite tone classification

CPU-only — no ML models, no external API calls.
Optionally reuses existing spaCy pipeline for POS/jargon if available.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter
from typing import Any, Dict, List, Tuple

from pipeline.config import (
    CASUAL_MARKERS,
    DEVANAGARI_THRESHOLD,
    EMOJI_HEAVY_THRESHOLD,
    EMOJI_MODERATE_THRESHOLD,
    FORMAL_MARKERS,
    FORMALITY_WEIGHTS,
    HINGLISH_LEXICON,
    HINGLISH_MIN_HITS,
    SLANG_HEAVY_THRESHOLD,
    SLANG_LEXICON,
    SLANG_MODERATE_THRESHOLD,
    VERBOSITY_CONCISE_MAX,
    VERBOSITY_MODERATE_MAX,
)
from pipeline.schemas import (
    BrevityPreference,
    CleanedProfile,
    EmojiProfile,
    HinglishProfile,
    IntensityLevel,
    LinguisticSignature,
    SlangProfile,
    TextSample,
    ToneClassification,
    VerbosityProfile,
)

logger = logging.getLogger(__name__)

# ─── Emoji regex (mirrors nlp_pipeline.py for validation) ────────────────────
_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "]+",
    flags=re.UNICODE,
)

# ─── Contraction pattern ─────────────────────────────────────────────────────
_CONTRACTION_RE = re.compile(
    r"\b\w+n[''`]t\b|\b\w+[''`]re\b|\b\w+[''`]ve\b|\b\w+[''`]ll\b|\b\w+[''`]d\b",
    re.I,
)

# ─── Repeated-char emphasis (e.g. "soooo", "yesss") ─────────────────────────
_REPEATED_CHAR_RE = re.compile(r"(.)\1{2,}", re.I)

# ─── Lazy spaCy handle ──────────────────────────────────────────────────────
_nlp = None


def _try_get_spacy():
    """Attempt to load spaCy; returns None on failure (graceful fallback)."""
    global _nlp
    if _nlp is None:
        try:
            import spacy
            from config import SPACY_MODEL
            _nlp = spacy.load(SPACY_MODEL)
        except Exception:
            _nlp = False    # sentinel
    return _nlp if _nlp is not False else None


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

class LinguisticEngine:
    """Analyse a CleanedProfile and produce a LinguisticSignature."""

    def analyze(self, profile: CleanedProfile) -> LinguisticSignature:
        """
        Full linguistic fingerprinting pipeline.

        Parameters
        ----------
        profile : CleanedProfile
            Output of Stage 1.

        Returns
        -------
        LinguisticSignature
            Validated Pydantic model with all linguistic features.
        """
        samples = profile.text_samples
        combined = profile.combined_text

        if not combined.strip():
            logger.warning("Empty text corpus — returning default LinguisticSignature")
            return LinguisticSignature()

        # ── Prioritize source for tone ───────────────────────────────────
        source, tone_text, tone_samples = self._get_tone_source(profile)
        if source == "recipient_post":
            logger.info("[TONE SOURCE] recipient_post (%d chars)", len(tone_text))
        else:
            logger.info("[TONE SOURCE] profile_text (fallback)")

        # ── Sub-analyses ─────────────────────────────────────────────────
        formality = self._compute_formality(tone_samples, tone_text)
        emoji_prof = self._detect_emoji_patterns(tone_text)
        slang_prof = self._detect_slang(tone_text)
        hinglish_prof = self._detect_hinglish(tone_text)
        verbosity_prof = self._compute_verbosity(tone_samples)

        # ── Tone classification ──────────────────────────────────────────
        tone = self._classify_tone(formality, emoji_prof, slang_prof)

        # ── POS tagging + jargon (Always use full combined corpus for technical depth) ──
        top_nouns, top_verbs, top_adjs, tech_jargon = self._extract_pos_features(combined)

        # ── Sentence-level stats ─────────────────────────────────────────
        sentences = _split_sentences(combined)
        sentence_lengths = [len(s.split()) for s in sentences if s.strip()]
        avg_sent_len = (
            sum(sentence_lengths) / len(sentence_lengths)
            if sentence_lengths else 0.0
        )
        total_words = sum(sentence_lengths)

        # ── Tone markers ─────────────────────────────────────────────────
        words_lower = set(combined.lower().split())
        tone_markers: Dict[str, Any] = {
            "casual_phrases": sorted(words_lower & CASUAL_MARKERS),
            "formal_phrases": sorted(words_lower & FORMAL_MARKERS),
            "technical_jargon": tech_jargon,
            "emoji_usage": emoji_prof.density,
            "contraction_count": len(_CONTRACTION_RE.findall(combined)),
            "exclamation_count": combined.count("!"),
        }

        return LinguisticSignature(
            formality_score=round(formality, 1),
            tone=tone,
            emoji=emoji_prof,
            slang=slang_prof,
            hinglish=hinglish_prof,
            verbosity=verbosity_prof,
            top_nouns=top_nouns,
            top_verbs=top_verbs,
            top_adjectives=top_adjs,
            technical_jargon=tech_jargon,
            avg_sentence_length=round(avg_sent_len, 1),
            total_words=total_words,
            total_sentences=len(sentences),
            tone_markers=tone_markers,
        )

    def _get_tone_source(self, profile: CleanedProfile) -> Tuple[str, str, List[TextSample]]:
        """
        Choose best text source for tone analysis.
        Priority: 
        1. Recipient post (tone_samples)
        2. All profile text (text_samples)
        """
        if profile.tone_samples:
            text = " ".join(s.text for s in profile.tone_samples)
            return "recipient_post", text, profile.tone_samples

        return "profile", profile.combined_text, profile.text_samples

    # ─── Formality Scoring ──────────────────────────────────────────────

    def _compute_formality(
        self, samples: List[TextSample], combined: str,
    ) -> float:
        """
        Multi-signal weighted formality score (0–100).

        Signals:
            formal_marker_density  – fraction of tokens matching FORMAL_MARKERS
            casual_marker_density  – fraction matching CASUAL_MARKERS (inverse)
            avg_sentence_length    – longer sentences → more formal
            contraction_ratio      – contractions → less formal
            punctuation_patterns   – excessive ! / ? → less formal
        """
        tokens = combined.lower().split()
        num_tokens = max(len(tokens), 1)
        token_set = set(tokens)

        # 1. Marker densities
        formal_hits = len(token_set & FORMAL_MARKERS)
        casual_hits = len(token_set & CASUAL_MARKERS)
        total_hits = formal_hits + casual_hits

        if total_hits > 0:
            marker_score = (formal_hits / total_hits) * 100
        else:
            marker_score = 50.0     # neutral when no markers

        # 2. Sentence length
        sentences = _split_sentences(combined)
        sent_lengths = [len(s.split()) for s in sentences if s.strip()]
        avg_len = sum(sent_lengths) / max(len(sent_lengths), 1)
        length_score = min(avg_len / 25.0, 1.0) * 100

        # 3. Contraction ratio
        contraction_count = len(_CONTRACTION_RE.findall(combined))
        contraction_ratio = contraction_count / max(len(sentences), 1)
        contraction_score = max(0, 100 - contraction_ratio * 80)

        # 4. Punctuation patterns (! and ? density)
        excl = combined.count("!")
        quest = combined.count("?")
        punct_density = (excl + quest) / max(num_tokens, 1)
        punct_score = max(0, 100 - punct_density * 500)

        # Weighted composite
        w = FORMALITY_WEIGHTS
        formality = (
            w["formal_marker_density"] * marker_score
            + w["casual_marker_density"] * (100 - marker_score)  # inverse of casual
            + w["avg_sentence_length"] * length_score
            + w["contraction_ratio"] * contraction_score
            + w["punctuation_patterns"] * punct_score
        )

        # Wait — the casual_marker_density weight should reward formality when
        # casual markers are low.  Re-think:
        #   marker_score already encodes formal/(formal+casual),
        #   so let's combine the two marker weights:
        combined_marker_weight = w["formal_marker_density"] + w["casual_marker_density"]
        formality = (
            combined_marker_weight * marker_score
            + w["avg_sentence_length"] * length_score
            + w["contraction_ratio"] * contraction_score
            + w["punctuation_patterns"] * punct_score
        )

        return max(0.0, min(100.0, formality))

    # ─── Emoji Detection ────────────────────────────────────────────────

    def _detect_emoji_patterns(self, text: str) -> EmojiProfile:
        """
        Emoji profiling via unicodedata category scanning + regex.

        Two detection methods for robustness:
            1. unicodedata.category(ch) in {'So', 'Sk'}
            2. Regex from known emoji ranges
        """
        unique_emojis: set = set()
        count = 0

        # Method 1: unicodedata
        for ch in text:
            cat = unicodedata.category(ch)
            if cat in ("So", "Sk"):
                unique_emojis.add(ch)
                count += 1

        # Method 2: regex (catches compound emojis)
        regex_matches = _EMOJI_RE.findall(text)
        for match in regex_matches:
            for ch in match:
                unique_emojis.add(ch)
            count += len(match)

        # Deduplicate count (average both methods)
        word_count = max(len(text.split()), 1)
        density = count / word_count

        # Classify
        if density >= EMOJI_HEAVY_THRESHOLD:
            style = IntensityLevel.HEAVY
        elif density >= EMOJI_MODERATE_THRESHOLD:
            style = IntensityLevel.MODERATE
        elif count > 0:
            style = IntensityLevel.MINIMAL
        else:
            style = IntensityLevel.NONE

        return EmojiProfile(
            density=round(density, 4),
            count=count,
            unique_emojis=sorted(unique_emojis)[:20],
            style=style,
        )

    # ─── Slang Detection ────────────────────────────────────────────────

    def _detect_slang(self, text: str) -> SlangProfile:
        """
        Slang detection via configurable lexicon + internet-speak patterns.

        Checks:
            1. Token overlap with SLANG_LEXICON
            2. Repeated-char emphasis (e.g. "soooo", "yesss")
            3. ALL-CAPS words (except <= 3 chars, which may be acronyms)
        """
        tokens = text.lower().split()
        num_tokens = max(len(tokens), 1)

        # Lexicon match
        detected: List[str] = []
        for tok in tokens:
            # Strip common punctuation from edges for matching
            clean = tok.strip(".,!?;:'\"()[]{}@#$%^&*")
            if clean in SLANG_LEXICON:
                detected.append(clean)

        # Repeated chars
        repeated_count = len(_REPEATED_CHAR_RE.findall(text))

        # ALL-CAPS emphasis (words > 3 chars that are fully uppercase)
        original_tokens = text.split()
        caps_count = sum(
            1 for t in original_tokens
            if len(t) > 3 and t.isupper() and t.isalpha()
        )

        total_slang = len(detected) + repeated_count + caps_count
        density = total_slang / num_tokens

        if density >= SLANG_HEAVY_THRESHOLD:
            style = IntensityLevel.HEAVY
        elif density >= SLANG_MODERATE_THRESHOLD:
            style = IntensityLevel.MODERATE
        elif total_slang > 0:
            style = IntensityLevel.MINIMAL
        else:
            style = IntensityLevel.NONE

        return SlangProfile(
            density=round(density, 4),
            count=total_slang,
            detected_terms=sorted(set(detected))[:30],
            style=style,
        )

    # ─── Hinglish Detection ─────────────────────────────────────────────

    def _detect_hinglish(self, text: str) -> HinglishProfile:
        """
        Three-layer Hinglish / code-switch detection.

        Layer 1: Devanagari script ratio
        Layer 2: Romanised Hindi lexicon matching
        Layer 3: Code-switching pattern (alternation in same sentence)
        """
        if not text:
            return HinglishProfile()

        tokens = text.lower().split()
        total_tokens = max(len(tokens), 1)

        # ── Layer 1: Devanagari script ───────────────────────────────────
        devanagari_count = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
        total_alpha = max(sum(1 for ch in text if ch.isalpha()), 1)
        devanagari_ratio = devanagari_count / total_alpha

        if devanagari_ratio > 0.5:
            return HinglishProfile(
                detected=True,
                confidence=0.9,
                hindi_token_ratio=devanagari_ratio,
                evidence=["Majority Devanagari script detected"],
            )

        # ── Layer 2: Romanised Hindi lexicon ─────────────────────────────
        clean_tokens = [
            t.strip(".,!?;:'\"()[]{}@#$%^&*") for t in tokens
        ]
        hindi_hits = [t for t in clean_tokens if t in HINGLISH_LEXICON]
        unique_hits = set(hindi_hits)
        hindi_ratio = len(hindi_hits) / total_tokens

        # ── Layer 3: Code-switching (Hindi + English in same sentence) ───
        sentences = _split_sentences(text)
        code_switch_count = 0
        for sent in sentences:
            sent_tokens = [
                t.strip(".,!?;:'\"()[]{}") for t in sent.lower().split()
            ]
            sent_hindi = [t for t in sent_tokens if t in HINGLISH_LEXICON]
            sent_english = [
                t for t in sent_tokens
                if t not in HINGLISH_LEXICON and t.isalpha() and len(t) > 1
            ]
            if len(sent_hindi) >= 2 and len(sent_english) >= 2:
                code_switch_count += 1

        # ── Decision ─────────────────────────────────────────────────────
        is_hinglish = (
            len(unique_hits) >= HINGLISH_MIN_HITS
            or devanagari_ratio > DEVANAGARI_THRESHOLD
            or code_switch_count >= 2
        )

        # Confidence: weighted composite
        confidence = min(1.0, (
            (len(unique_hits) / max(HINGLISH_MIN_HITS, 1)) * 0.5
            + (devanagari_ratio / max(DEVANAGARI_THRESHOLD, 0.01)) * 0.3
            + (code_switch_count / max(len(sentences), 1)) * 0.2
        ))

        return HinglishProfile(
            detected=is_hinglish,
            confidence=round(confidence, 3),
            hindi_token_ratio=round(hindi_ratio, 4),
            evidence=sorted(unique_hits)[:15] if is_hinglish else [],
        )

    # ─── Verbosity Analysis ─────────────────────────────────────────────

    def _compute_verbosity(self, samples: List[TextSample]) -> VerbosityProfile:
        """Analyse message length patterns across text samples."""
        if not samples:
            return VerbosityProfile()

        lengths = [len(s.text.split()) for s in samples]
        avg = sum(lengths) / max(len(lengths), 1)
        mx = max(lengths) if lengths else 0

        if avg <= VERBOSITY_CONCISE_MAX:
            pref = BrevityPreference.CONCISE
        elif avg <= VERBOSITY_MODERATE_MAX:
            pref = BrevityPreference.MODERATE
        else:
            pref = BrevityPreference.VERBOSE

        return VerbosityProfile(
            avg_message_length=round(avg, 1),
            max_message_length=mx,
            brevity_preference=pref,
        )

    # ─── Tone Classification ────────────────────────────────────────────

    def _classify_tone(
        self,
        formality: float,
        emoji: EmojiProfile,
        slang: SlangProfile,
    ) -> ToneClassification:
        """
        Principled decision tree on composite features.

        Not ML — deterministic, explainable, and fast.
        """
        emoji_active = emoji.style in (IntensityLevel.HEAVY, IntensityLevel.MODERATE)
        slang_active = slang.style in (IntensityLevel.HEAVY, IntensityLevel.MODERATE)

        if formality > 70 and not emoji_active and not slang_active:
            return ToneClassification.FORMAL
        if formality < 35 or slang.style == IntensityLevel.HEAVY:
            return ToneClassification.CASUAL
        if 35 <= formality <= 70:
            if emoji_active or slang_active:
                return ToneClassification.MIXED
        return ToneClassification.PROFESSIONAL

    # ─── POS Tagging + Jargon (optional spaCy) ──────────────────────────

    def _extract_pos_features(
        self, text: str,
    ) -> Tuple[List[str], List[str], List[str], List[str]]:
        """
        Extract top nouns, verbs, adjectives, and technical jargon.

        Uses spaCy if available; falls back to simple frequency heuristic.
        """
        nlp = _try_get_spacy()
        max_chars = 100_000
        truncated = text[:max_chars]

        nouns: Counter = Counter()
        verbs: Counter = Counter()
        adjectives: Counter = Counter()

        if nlp is not None:
            doc = nlp(truncated)
            for token in doc:
                if token.is_stop or token.is_punct or token.is_space:
                    continue
                lemma = token.lemma_.lower().strip()
                if len(lemma) < 2:
                    continue
                if token.pos_ == "NOUN":
                    nouns[lemma] += 1
                elif token.pos_ == "VERB":
                    verbs[lemma] += 1
                elif token.pos_ == "ADJ":
                    adjectives[lemma] += 1
        else:
            # Fallback: treat every word as a potential noun (frequency-based)
            logger.info("spaCy unavailable — using frequency-based feature extraction")
            for word in truncated.lower().split():
                clean = word.strip(".,!?;:'\"()[]{}@#$%^&*")
                if len(clean) >= 3 and clean.isalpha():
                    nouns[clean] += 1

        # Technical jargon extraction
        tech_jargon = _extract_jargon(nouns)

        return (
            [w for w, _ in nouns.most_common(20)],
            [w for w, _ in verbs.most_common(10)],
            [w for w, _ in adjectives.most_common(10)],
            tech_jargon,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _split_sentences(text: str) -> List[str]:
    """
    Sentence splitting — tries NLTK, falls back to regex.
    """
    try:
        from nltk.tokenize import sent_tokenize
        # Ensure punkt data is available
        import nltk
        try:
            nltk.data.find("tokenizers/punkt_tab")
        except LookupError:
            try:
                nltk.data.find("tokenizers/punkt")
            except LookupError:
                nltk.download("punkt", quiet=True)
                nltk.download("punkt_tab", quiet=True)
        return sent_tokenize(text[:100_000])
    except Exception:
        # Regex fallback
        return [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]


# Technical jargon domains (mirror of nlp_pipeline.py TECH_DOMAINS)
_TECH_DOMAINS = {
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

_ALL_TECH: set = set()
for _terms in _TECH_DOMAINS.values():
    _ALL_TECH |= _terms


def _extract_jargon(nouns: Counter) -> List[str]:
    """Identify domain-specific jargon from noun frequency."""
    jargon = []
    for word, count in nouns.most_common(50):
        if word in _ALL_TECH and count >= 2:
            jargon.append(word)
    return jargon[:15]
