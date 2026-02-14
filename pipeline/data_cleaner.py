"""
Stage 1 — Data Cleaning & Normalization.

Accepts raw scrape results (List[Dict]) from the existing scraper pipeline,
cleans / normalizes text, extracts identity fields using configurable source
priority, and outputs a validated CleanedProfile.

Does NOT modify any scraper code.  Imports only from:
    - pipeline.schemas
    - pipeline.config
    - analysis.deduplication (is_boilerplate, clean_text — read-only reuse)
    - html (stdlib)
"""

from __future__ import annotations

import html
import logging
import re
import unicodedata
from typing import Any, Dict, List

from pipeline.config import (
    SOURCE_PRIORITY,
    SOURCE_TYPE_PRIORITY,
    TEXT_SAMPLE_MAX_CHARS,
    TEXT_SAMPLE_MIN_CHARS,
)
from pipeline.schemas import CleanedProfile, TextSample
from analysis.experience_extractor import extract_experiences

logger = logging.getLogger(__name__)

# ─── Lazy ftfy import (optional, graceful fallback) ──────────────────────────
_ftfy = None


def _get_ftfy():
    global _ftfy
    if _ftfy is None:
        try:
            import ftfy as _f
            _ftfy = _f
        except ImportError:
            logger.debug("ftfy not installed — using stdlib normalisation only")
            _ftfy = False           # sentinel: attempted, not available
    return _ftfy if _ftfy is not False else None


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

class DataCleaner:
    """Clean and normalise raw scrape results into a structured CleanedProfile."""

    def clean(self, scrape_results: List[Dict]) -> CleanedProfile:
        """
        Main entry point.

        Parameters
        ----------
        scrape_results : list of dicts
            Each dict has keys: platform, data, raw_text, metadata, success.

        Returns
        -------
        CleanedProfile
            Validated Pydantic model ready for linguistic analysis.
        """
        successful = [r for r in scrape_results if r.get("success", True)]

        if not successful:
            logger.warning("All scrape results empty or failed — returning blank profile")
            return CleanedProfile()

        # 1. Extract identity with source priority
        identity = self._extract_identity(successful)

        # 2. Collect and clean text samples
        samples = self._collect_text_samples(successful)

        # 3. Detect language hints from combined text
        combined = " ".join(s.text for s in samples)
        lang = _detect_language_hints(combined) if combined else "en"

        # 4. Gather raw platform data (pass-through for interest mining)
        raw_data: Dict[str, Dict] = {}
        for r in successful:
            plat = r.get("platform", "unknown")
            raw_data[plat] = r.get("data", {})

        # 5. Extract experiences from combined LinkedIn text (Strict user logic)
        linkedin_text = ""
        for sample in samples:
            if sample.platform in ["linkedin", "linkedin_manual"]:
                linkedin_text += (sample.text or "") + "\n"

        if linkedin_text.strip():
            extracted_exps = extract_experiences(linkedin_text)
            logger.info("[EXTRACTED EXPERIENCES]")
            logger.info(extracted_exps)
        else:
            extracted_exps = []

        # Verification Logging
        logger.info(f"📊 Raw platform data keys: {list(raw_data.keys())}")
        li_manual = raw_data.get("linkedin_manual", {})
        logger.info(f"📊 LinkedIn manual skills: {li_manual.get('skills')}")
        logger.info(f"📊 LinkedIn manual about: {str(li_manual.get('about', ''))[:50]}...")

        cleaned_profile = CleanedProfile(
            name=identity.get("name", ""),
            role=identity.get("role", ""),
            company=identity.get("company", ""),
            location=identity.get("location", ""),
            linkedin_url=identity.get("linkedin_url", ""),
            twitter_handle=identity.get("twitter_handle", ""),
            github_username=identity.get("github_username", ""),
            tenure=identity.get("tenure", ""),
            experiences=extracted_exps,
            skills=raw_data.get("linkedin_manual", {}).get("skills", []) or raw_data.get("linkedin", {}).get("skills", []),
            about=raw_data.get("linkedin_manual", {}).get("about", "") or raw_data.get("linkedin", {}).get("profile", {}).get("about", ""),
            text_samples=samples,
            tone_samples=[s for s in samples if s.source_type == "tone_sample"],
            combined_text=combined,
            total_chars=len(combined),
            platforms_present=list({r.get("platform", "") for r in successful}),
            language_hint=lang,
            raw_platform_data=raw_data,
        )

        logger.info("[CLEANED PROFILE]")
        logger.info(cleaned_profile)
        return cleaned_profile

    # ─── Identity Extraction ────────────────────────────────────────────

    def _extract_identity(self, results: List[Dict]) -> Dict[str, str]:
        """Extract identity fields using configurable source priority (Twitter > GitHub > LinkedIn)."""
        fields = [
            "name", "role", "company", "location", "tenure",
            "linkedin_url", "twitter_handle", "github_username",
        ]
        candidates: Dict[str, List[tuple]] = {f: [] for f in fields}

        for result in results:
            platform = result.get("platform", "")
            data = result.get("data", {})
            meta = result.get("metadata", {})
            source_type = meta.get("source_type", "core")

            score = (
                SOURCE_PRIORITY.get(platform, 0) * 10
                + SOURCE_TYPE_PRIORITY.get(source_type, 0)
            )

            if platform == "twitter":
                profile = data.get("profile", {})
                candidates["name"].append((profile.get("name", ""), score))
                candidates["location"].append((profile.get("location", ""), score))
                candidates["twitter_handle"].append((meta.get("handle", ""), score))

                description = profile.get("description", "") or profile.get("bio", "")
                if description:
                    role_match = re.search(
                        r"([^@|,|•|·]+)\s+(@|at|of)\s+([^@|,|•|·|!]+)",
                        description, re.I,
                    )
                    if role_match:
                        candidates["role"].append((role_match.group(1).strip(), score - 2))
                        candidates["company"].append((role_match.group(3).strip(), score - 2))
                    else:
                        segment = description.split("|")[0].split("·")[0].split(",")[0].strip()
                        if len(segment) < 100:
                            candidates["role"].append((segment, score - 5))

            elif platform == "github":
                profile = data.get("profile", {})
                candidates["name"].append((profile.get("name", ""), score))
                candidates["company"].append((profile.get("company", ""), score))
                candidates["location"].append((profile.get("location", ""), score))
                candidates["github_username"].append((meta.get("username", ""), score))

            elif platform == "linkedin":
                profile = data.get("profile", {})
                candidates["name"].append((profile.get("name") or profile.get("fullName", ""), score))
                candidates["role"].append((profile.get("headline", ""), score))
                candidates["location"].append((profile.get("location", ""), score))
                candidates["linkedin_url"].append((meta.get("url", ""), score))

                experience = data.get("experience", [])
                if experience:
                    current = experience[0]
                    candidates["company"].append((current.get("company", ""), score))
                    candidates["tenure"].append((current.get("dates", ""), score))

            elif platform == "company":
                candidates["company"].append((data.get("company_name", ""), score))

            elif platform == "linkedin_manual":
                # High priority for manual OCR extraction
                ocr_id = data.get("ocr_identity", {})
                if ocr_id:
                    candidates["name"].append((ocr_id.get("name", ""), score + 5))
                    candidates["role"].append((ocr_id.get("role", ""), score + 5))
                    candidates["company"].append((ocr_id.get("company", ""), score + 5))
                
                profile = data.get("profile", {})
                candidates["name"].append((profile.get("name", ""), score))
                candidates["role"].append((profile.get("role", ""), score))
                candidates["company"].append((profile.get("company", ""), score))

        # Pick highest-scoring non-empty value for each field
        out: Dict[str, str] = {}
        for field in fields:
            valid = [(v, s) for v, s in candidates[field] if v]
            valid.sort(key=lambda x: x[1], reverse=True)
            
            val = ""
            if valid:
                if field == "name":
                    # For name, we want to skip things that look like usernames
                    # unless it's our only option
                    for candidate_val, score in valid:
                        if not self._is_username(candidate_val):
                            val = candidate_val
                            break
                    if not val: # Fallback to top score even if it looks like a username
                        val = valid[0][0]
                else:
                    val = valid[0][0]
            
            # Clean OCR junk from role
            if field == "role" and val:
                val = re.sub(r'^[^a-zA-Z]+', '', val)   # remove leading symbols
                val = val.replace("Al", "AI")           # fix common OCR confusion
                val = val.strip()
            
            out[field] = val

        return out

    def _is_username(self, text: str) -> bool:
        """Heuristic to detect if a string is likely a username rather than a real name."""
        if not text:
            return False
        # Usernames are often all lowercase, have numbers, underscores/dashes, or no spaces
        has_space = " " in text.strip()
        has_digit = any(c.isdigit() for c in text)
        all_lower = text.islower()
        has_special = any(c in text for c in ["_", "-", "@"])
        
        # Real names usually have spaces and mix of cases, and no numbers/underscores
        if not has_space:
            return True
        if has_digit or has_special:
            return True
        if all_lower and len(text.split()) < 3: # "arnav sonavane" but not "Arnav Sonavane"
            return True
        return False

    # ─── Text Sample Collection ─────────────────────────────────────────

    def _collect_text_samples(self, results: List[Dict]) -> List[TextSample]:
        """Extract, clean, and tag text samples from scrape outputs."""
        samples: List[TextSample] = []

        for result in results:
            platform = result.get("platform", "unknown")
            raw_text = result.get("raw_text", "")
            data = result.get("data", {})

            # Special handling for manual OCR text
            if platform == "linkedin_manual":
                if raw_text:
                    # CRITICAL: Preserve newlines for OCR experience extraction
                    cleaned = _normalize_text(raw_text, preserve_newlines=True)
                    if cleaned and len(cleaned) >= TEXT_SAMPLE_MIN_CHARS:
                        samples.append(TextSample(
                            text=cleaned[:TEXT_SAMPLE_MAX_CHARS],
                            platform="linkedin",  # Treat as LinkedIn for analysis
                            source_type="ocr_manual",
                        ))
                continue

            # Structured data first (higher quality)
            structured = _extract_structured_text(data, platform)
            for text, source_type in structured:
                cleaned = _normalize_text(text)
                if cleaned and len(cleaned) >= TEXT_SAMPLE_MIN_CHARS:
                    samples.append(TextSample(
                        text=cleaned[:TEXT_SAMPLE_MAX_CHARS],
                        platform=platform,
                        source_type=source_type,
                    ))

            # Raw text fallback (paragraph-split)
            if raw_text:
                paragraphs = re.split(r"\n{2,}", raw_text)
                for para in paragraphs:
                    cleaned = _normalize_text(para)
                    if cleaned and len(cleaned) >= TEXT_SAMPLE_MIN_CHARS:
                        # Skip boilerplate (reuse existing logic)
                        if _is_likely_boilerplate(cleaned):
                            continue
                        samples.append(TextSample(
                            text=cleaned[:TEXT_SAMPLE_MAX_CHARS],
                            platform=platform,
                            source_type="raw",
                        ))

        logger.info("Collected %d text samples from %d scrape results",
                     len(samples), len(results))
        return samples


# ═══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS (module-level)
# ═══════════════════════════════════════════════════════════════════════════════

def _normalize_text(raw: str, preserve_newlines: bool = False) -> str:
    """Multi-layer text normalisation pipeline."""
    if not raw:
        return ""

    text = raw

    # Layer 1: ftfy unicode fix-up (if available)
    ftfy_mod = _get_ftfy()
    if ftfy_mod is not None:
        text = ftfy_mod.fix_text(text)

    # Layer 2: HTML entity decoding
    text = html.unescape(text)

    # Layer 3: Unicode NFKC normalisation (canonical decomposition → composition)
    text = unicodedata.normalize("NFKC", text)

    # Layer 4: Strip URLs (keep text content)
    text = re.sub(r"https?://\S+", "", text)

    # Layer 5: Normalise whitespace (collapse runs, strip leading/trailing)
    if preserve_newlines:
        # Collapse horizontal spaces but keep newlines
        text = re.sub(r"[ \t]+", " ", text).strip()
    else:
        text = re.sub(r"\s+", " ", text).strip()

    # Layer 6: Reduce excessive punctuation (e.g. !!!!! → !!)
    text = re.sub(r"([!?.]){3,}", r"\1\1", text)

    return text


def _extract_structured_text(data: Dict, platform: str) -> List[tuple]:
    """Extract (text, source_type) pairs from structured scrape data."""
    chunks: List[tuple] = []

    if platform == "twitter":
        profile = data.get("profile", {})
        bio = profile.get("bio", "") or profile.get("description", "")
        if bio:
            chunks.append((bio, "bio"))
        for tweet in data.get("tweets", []):
            text = tweet.get("text", "")
            if text:
                chunks.append((text, "tweet"))

    elif platform == "github":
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
        for res in data.get("search_results", []):
            snippet = res.get("snippet", "")
            if snippet:
                chunks.append((snippet, "news_snippet"))
        website = data.get("website_info", {})
        if website.get("description"):
            chunks.append((website["description"], "company_description"))
        if website.get("about_text"):
            chunks.append((website["about_text"], "company_about"))

    return chunks


# Lightweight boilerplate check (avoids importing analysis.deduplication to
# keep pipeline fully self-contained; mirrors the patterns)
_BOILERPLATE_RE = [
    re.compile(r"cookie|privacy policy|terms of (service|use)", re.I),
    re.compile(r"subscribe|newsletter|sign up|log in|join now", re.I),
    re.compile(r"©\s*\d{4}|all rights reserved", re.I),
    re.compile(r"^(home|about|contact|faq|help|menu|navigation)\s*$", re.I | re.M),
    re.compile(r"loading\.\.\.|please wait", re.I),
]


def _is_likely_boilerplate(text: str) -> bool:
    if len(text.strip()) < TEXT_SAMPLE_MIN_CHARS:
        return True
    return any(p.search(text) for p in _BOILERPLATE_RE)


def _detect_language_hints(text: str) -> str:
    """
    Lightweight language-hint detection.

    Returns one of: 'en', 'hi', 'hinglish', 'mixed'.
    Full Hinglish analysis lives in linguistic_engine; this is a quick pre-check.
    """
    if not text:
        return "en"

    # Devanagari character ratio
    devanagari_count = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
    total_alpha = sum(1 for ch in text if ch.isalpha())
    if total_alpha == 0:
        return "en"

    devanagari_ratio = devanagari_count / total_alpha

    if devanagari_ratio > 0.5:
        return "hi"
    elif devanagari_ratio > 0.05:
        return "hinglish"

    return "en"
