"""
Pipeline-specific configuration.
Imports base config values where needed; adds pipeline-only settings.
"""

from pathlib import Path
from config import (
    BASE_DIR, DATA_DIR, FORMAL_MARKERS, CASUAL_MARKERS,
)

# ─── Paths ────────────────────────────────────────────────────────────────────
CHROMA_PERSIST_DIR = str(DATA_DIR / "chroma_db")

# ─── Source Priority (LinkedIn > Twitter > GitHub) ────────────────────────────
# Higher number = higher trust for identity fields
SOURCE_PRIORITY = {
    "linkedin_manual": 4, # Highest trust (User provided)
    "linkedin": 3,
    "twitter":  2,
    "github":   1,
    "company":  0,
}

SOURCE_TYPE_PRIORITY = {
    "core": 2,
    "primary": 2,
    "enrichment": 1,
}

# ─── Text Cleaning ───────────────────────────────────────────────────────────
TEXT_SAMPLE_MIN_CHARS = 15
TEXT_SAMPLE_MAX_CHARS = 50_000

# ─── Formality Scoring Weights ───────────────────────────────────────────────
FORMALITY_WEIGHTS = {
    "formal_marker_density":  0.25,
    "casual_marker_density":  0.25,
    "avg_sentence_length":    0.20,
    "contraction_ratio":      0.15,
    "punctuation_patterns":   0.15,
}

# ─── Emoji Thresholds ────────────────────────────────────────────────────────
EMOJI_HEAVY_THRESHOLD = 0.05
EMOJI_MODERATE_THRESHOLD = 0.01

# ─── Slang ────────────────────────────────────────────────────────────────────
SLANG_HEAVY_THRESHOLD = 0.08
SLANG_MODERATE_THRESHOLD = 0.03

# Extended slang lexicon (superset of CASUAL_MARKERS from base config)
SLANG_LEXICON = CASUAL_MARKERS | {
    "u", "r", "ur", "pls", "plz", "thx", "ty", "np", "idk",
    "ikr", "smh", "af", "rn", "dm", "hmu", "irl", "fomo",
    "goat", "lit", "fire", "cap", "nocap", "bet", "vibes",
    "slay", "based", "cringe", "copium", "bussin", "ratio",
    "w", "l", "ong", "frfr", "istg", "lowkey", "highkey",
}

# ─── Hinglish Detection ──────────────────────────────────────────────────────
HINGLISH_LEXICON = {
    "kya", "kyu", "kyun", "hai", "ho", "tha", "thi", "yeh", "ye", "vo", "woh",
    "ek", "do", "teen", "sa", "hi", "phir", "phirse", "nikla", "nikli",
    "gaya", "gayi", "kar", "karo", "karna", "acha", "achha", "bhai", "yaar",
    "ka", "ki", "ke", "ne", "se", "ko", "uda", "diya", "thak", "nahi",
    "bohot", "bahut", "theek", "matlab", "dekho", "chalo", "bolo", "suno",
    "kaise", "kaisa", "kuch", "arre", "haan", "ji", "abhi", "toh", "mein",
    "tera", "mera", "isko", "usko", "koi", "sab", "aur", "lekin", "kyunki",
    "pehle", "baad", "dhang", "bilkul", "zaroor", "pakka", "sahi", "galat", "samajh",
}
HINGLISH_MIN_HITS = 3
DEVANAGARI_THRESHOLD = 0.05   # fraction of chars in Devanagari range

# ─── Verbosity Thresholds ────────────────────────────────────────────────────
VERBOSITY_CONCISE_MAX = 25    # avg words per message
VERBOSITY_MODERATE_MAX = 75

# ─── Embedding ────────────────────────────────────────────────────────────────
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHROMA_COLLECTION_NAME = "persona_vectors"
SIMILARITY_TOP_K = 5

# ─── Pipeline Version ────────────────────────────────────────────────────────
PIPELINE_VERSION = "2.0"
