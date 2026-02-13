"""
Manual LinkedIn Input Processor — Fallback for when LinkedIn scraper fails.

Converts user-pasted LinkedIn profile text into a standardized ScrapeResult
that can be fed into the existing persona pipeline.
"""

import re
import logging
from typing import Dict

logger = logging.getLogger(__name__)


def build_manual_linkedin_scrape(linkedin_text: str) -> Dict:
    """
    Convert raw LinkedIn text into a ScrapeResult-compatible dict.
    
    This acts as a fallback when the LinkedIn scraper fails or is unavailable.
    
    Args:
        linkedin_text: Raw text from LinkedIn profile (headline, about, experience, etc.)
    
    Returns:
        ScrapeResult-compatible dict with:
        - platform: "linkedin_manual"
        - data: {"source": "manual_input"}
        - raw_text: cleaned text
        - success: True
        - metadata: {"manual": True, "char_count": N}
    
    Example:
        >>> text = "AI Researcher at OpenAI. Working on GPT-4 and multimodal systems."
        >>> result = build_manual_linkedin_scrape(text)
        >>> result["success"]
        True
        >>> result["platform"]
        'linkedin_manual'
    """
    if not linkedin_text or not linkedin_text.strip():
        logger.warning("Manual LinkedIn text is empty")
        return {
            "platform": "linkedin_manual",
            "data": {},
            "raw_text": "",
            "success": False,
            "error": "Empty input text",
            "metadata": {"manual": True},
        }
    
    # ── Text Cleaning ─────────────────────────────────────────────────────
    cleaned = linkedin_text.strip()
    
    # Remove URLs
    cleaned = re.sub(r"http[s]?://\S+", "", cleaned)
    
    # Remove email addresses (privacy)
    cleaned = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "", cleaned)
    
    # Remove excessive whitespace
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    
    # Remove repeated line breaks (max 2 consecutive)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    
    # Remove common LinkedIn UI artifacts
    cleaned = re.sub(r"(Connect|Message|Follow|View profile)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\d+ connections?", "", cleaned)
    cleaned = re.sub(r"\d+ followers?", "", cleaned)
    
    cleaned = cleaned.strip()
    
    # ── Signal Extraction (Optional enrichment) ──────────────────────────
    # We could extract specific fields here, but for simplicity,
    # we'll let the persona pipeline handle extraction from raw_text
    
    char_count = len(cleaned)
    
    logger.info("Manual LinkedIn text processed: %d chars after cleaning", char_count)
    
    # ── Return ScrapeResult-compatible dict ──────────────────────────────
    return {
        "platform": "linkedin_manual",
        "data": {
            "source": "manual_input",
            "profile": {},  # Pipeline will extract from raw_text
        },
        "raw_text": cleaned,
        "success": True,
        "error": None,
        "metadata": {
            "manual": True,
            "char_count": char_count,
            "original_length": len(linkedin_text),
        },
    }


def extract_basic_signals(text: str) -> Dict:
    """
    Optional: Extract basic signals from LinkedIn text for enrichment.
    
    This is not required for the pipeline to work (it extracts from raw_text anyway),
    but can provide quick insights for logging.
    
    Args:
        text: Cleaned LinkedIn text
    
    Returns:
        Dict with extracted signals (name, role, company, etc.)
    """
    signals = {}
    
    # Common role keywords
    role_keywords = [
        "founder", "ceo", "cto", "vp", "director", "manager", "engineer",
        "scientist", "researcher", "developer", "designer", "analyst",
        "lead", "head", "chief", "president", "partner"
    ]
    
    # Search for role patterns
    for keyword in role_keywords:
        pattern = rf"\b({keyword})\b.*?(?:at|@)\s+([A-Z][A-Za-z0-9\s&]+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            signals["role"] = match.group(1)
            signals["company"] = match.group(2).strip()
            break
    
    # Common skill keywords
    skill_keywords = [
        "AI", "ML", "machine learning", "deep learning", "NLP", "computer vision",
        "data science", "python", "tensorflow", "pytorch", "kubernetes", "AWS",
        "product management", "marketing", "sales", "finance"
    ]
    
    found_skills = []
    for skill in skill_keywords:
        if re.search(rf"\b{re.escape(skill)}\b", text, re.IGNORECASE):
            found_skills.append(skill)
    
    if found_skills:
        signals["skills"] = found_skills[:10]  # Cap at 10
    
    return signals
