"""
Centralized configuration for the OSINT Persona Intelligence System.
All settings, paths, timeouts, and platform-specific config live here.
"""

import os
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "personas.db"

# Ensure dirs exist
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ─── Scraper Settings ────────────────────────────────────────────────────────
SCRAPER_TIMEOUT = 45  # seconds, hard timeout per scraper
REQUEST_TIMEOUT = 15  # seconds, per HTTP request

# Human-like delays for Playwright scrapers (min, max) in seconds
HUMAN_DELAY = (1.0, 3.0)

# ─── User Agents ──────────────────────────────────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_2) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# ─── GitHub ───────────────────────────────────────────────────────────────────
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"

# ─── LinkedIn ─────────────────────────────────────────────────────────────────
LINKEDIN_COOKIES_PATH = os.environ.get(
    "LINKEDIN_COOKIES_PATH",
    str(DATA_DIR / "linkedin_cookies.json")
)

# ─── Twitter / X ──────────────────────────────────────────────────────────────
TWITTER_BASE_URL = "https://x.com"

# ─── Company Scraper ─────────────────────────────────────────────────────────
SEARCH_ENGINE_URL = "https://html.duckduckgo.com/html/"

# ─── Apify Enrichment ─────────────────────────────────────────────────────────
APIFY_API_TOKEN = os.environ.get("APIFY_API_TOKEN", "")

# ─── NLP Settings ─────────────────────────────────────────────────────────────
SPACY_MODEL = "en_core_web_sm"
TOP_NOUNS = 20
TOP_VERBS = 10
TOP_ADJECTIVES = 10

# Formality markers
FORMAL_MARKERS = {
    "furthermore", "moreover", "consequently", "therefore", "nevertheless",
    "notwithstanding", "henceforth", "accordingly", "thus", "hereby",
    "pursuant", "regarding", "pertaining", "whereas", "aforementioned",
}
CASUAL_MARKERS = {
    "lol", "omg", "tbh", "imo", "imho", "btw", "fyi", "ngl", "fr",
    "gonna", "wanna", "gotta", "kinda", "sorta", "ya", "yeah", "nah",
    "hey", "yo", "dude", "bro", "lmao", "rofl", "smh", "bruh",
}

# ─── Platform Priority Weights ───────────────────────────────────────────────
PLATFORM_WEIGHTS = {
    "linkedin": 0.35,
    "github": 0.25,
    "twitter": 0.25,
    "company": 0.15,
}

# ─── Social Proof ─────────────────────────────────────────────────────────────
MAX_SIMILAR_PERSONAS = 10
TOP_PROVEN_TEMPLATES = 3
