"""
Persona Synthesis — aggregates all scraper and analysis outputs into
a structured persona profile for outreach personalisation.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import database as db
from analysis.nlp_pipeline import LinguisticFingerprint

logger = logging.getLogger(__name__)


def synthesise_persona(
    scrape_results: List[Dict],
    fingerprint: LinguisticFingerprint,
    social_proof: Dict,
    corpus_stats: Dict = None,
) -> Dict[str, Any]:
    """
    Build the final structured persona profile from all data sources.

    Returns the full persona JSON matching the specification.
    """
    # ── Extract basic info from scraper outputs ─────────────────────────
    basic_info = _extract_basic_info(scrape_results)

    # ── Build interest clusters ─────────────────────────────────────────
    interests = _build_interest_clusters(scrape_results, fingerprint)

    # ── Build engagement style ──────────────────────────────────────────
    engagement = _build_engagement_style(scrape_results)

    # ── Query knowledge base for proven templates ───────────────────────
    role = basic_info.get("role", "")
    company = basic_info.get("company", "")
    kb_templates = db.get_proven_templates(role=role, company=company, limit=3)

    # ── Assemble the profile ────────────────────────────────────────────
    persona = {
        "basic_info": basic_info,
        "linguistic_fingerprint": {
            "formality_score": fingerprint.formality_score,
            "top_nouns": [w for w, _ in fingerprint.top_nouns],
            "top_verbs": [w for w, _ in fingerprint.top_verbs],
            "top_adjectives": [w for w, _ in fingerprint.top_adjectives],
            "tone_markers": fingerprint.tone_markers,
            "avg_sentence_length": fingerprint.avg_sentence_length,
            "emoji_usage": fingerprint.emoji_usage,
            "total_words_analysed": fingerprint.total_words,
            "technical_jargon": fingerprint.technical_jargon,
        },
        "interests_clusters": interests,
        "social_proof_intel": social_proof,
        "engagement_style": engagement,
        "knowledge_base": {
            "proven_templates": [
                {
                    "framework": t.get("framework_type", ""),
                    "success_score": t.get("success_score", 0),
                    "preview": t.get("template_text", "")[:150],
                }
                for t in kb_templates
            ],
            "similar_personas_count": len(
                db.get_similar_personas(role=role, company=company)
            ),
        },
        "metadata": {
            "generated_at": datetime.utcnow().isoformat(),
            "platforms_scraped": [
                r.get("platform") for r in scrape_results if r.get("success", True)
            ],
            "corpus_stats": corpus_stats or {},
        },
    }

    return persona


def store_persona(persona: Dict, scrape_results: List[Dict]) -> int:
    """Persist the persona and all scrape data to SQLite. Returns persona_id."""
    basic = persona.get("basic_info", {})

    # Upsert the persona record
    persona_id = db.upsert_persona(
        name=basic.get("name", "Unknown"),
        role=basic.get("role", ""),
        company=basic.get("company", ""),
        tenure=basic.get("tenure", ""),
        linkedin_url=basic.get("linkedin_url", ""),
        twitter_handle=basic.get("twitter_handle", ""),
        github_username=basic.get("github_username", ""),
        profile_json=json.dumps(persona, default=str),
    )

    # Store individual scrape results
    for result in scrape_results:
        if result.get("success", True):
            db.store_scrape(
                persona_id=persona_id,
                platform=result.get("platform", ""),
                data=result.get("data", {}),
                raw_text=result.get("raw_text", ""),
            )

    # Store linguistic profile
    fingerprint = persona.get("linguistic_fingerprint", {})
    if fingerprint:
        db.store_linguistic_profile(persona_id, fingerprint)

    # Store social proof records
    proof = persona.get("social_proof_intel", {})
    for proof_type, entries in proof.items():
        for entry in (entries if isinstance(entries, list) else []):
            db.store_social_proof(
                persona_id=persona_id,
                proof_type=proof_type,
                source_platform=entry.get("platform", "derived"),
                evidence=entry,
                effectiveness=entry.get("engagement_score", 0) / 100 if entry.get("engagement_score") else 0,
            )

    return persona_id


# ─── Internal helpers ────────────────────────────────────────────────────────

def _extract_basic_info(scrape_results: List[Dict]) -> Dict:
    """Pull basic identity info from scrapers, preferring LinkedIn."""
    info = {
        "name": "",
        "role": "",
        "company": "",
        "tenure": "",
        "location": "",
        "linkedin_url": "",
        "twitter_handle": "",
        "github_username": "",
    }

    for result in scrape_results:
        platform = result.get("platform", "")
        data = result.get("data", {})
        meta = result.get("metadata", {})

        if platform == "linkedin":
            profile = data.get("profile", {})
            info["name"] = info["name"] or profile.get("name", "")
            info["role"] = info["role"] or profile.get("headline", "")
            info["location"] = info["location"] or profile.get("location", "")
            info["linkedin_url"] = meta.get("url", "")

            # Extract tenure from experience
            experience = data.get("experience", [])
            if experience:
                current = experience[0]
                info["company"] = info["company"] or current.get("company", "")
                info["tenure"] = current.get("dates", "")

        elif platform == "github":
            profile = data.get("profile", {})
            info["name"] = info["name"] or profile.get("name", "")
            info["company"] = info["company"] or profile.get("company", "")
            info["location"] = info["location"] or profile.get("location", "")
            info["github_username"] = meta.get("username", "")

        elif platform == "twitter":
            profile = data.get("profile", {})
            info["name"] = info["name"] or profile.get("name", "")
            info["location"] = info["location"] or profile.get("location", "")
            info["twitter_handle"] = meta.get("handle", "")

        elif platform == "company":
            info["company"] = info["company"] or data.get("company_name", "")

    return info


def _build_interest_clusters(
    scrape_results: List[Dict],
    fingerprint: LinguisticFingerprint,
) -> Dict[str, List[str]]:
    """Build interest clusters from scraped data and NLP analysis."""
    professional = set()
    personal = set()
    pain_points = set()

    for result in scrape_results:
        platform = result.get("platform", "")
        data = result.get("data", {})

        if platform == "github":
            # Tech stack = professional interests
            for tech in data.get("tech_stack", []):
                professional.add(tech)
            for repo in data.get("top_repos", [])[:5]:
                for topic in repo.get("topics", []):
                    professional.add(topic)

        elif platform == "twitter":
            analysis = data.get("analysis", {})
            for tag in analysis.get("top_hashtags", []):
                professional.add(tag)
            # Tweets mentioning problems = pain points
            for tweet in data.get("tweets", []):
                text = tweet.get("text", "").lower()
                if any(kw in text for kw in ["struggle", "problem", "issue", "frustrated",
                                               "annoying", "wish", "need", "looking for",
                                               "anyone know", "help"]):
                    pain_points.add(text[:80].strip())

        elif platform == "linkedin":
            for skill in data.get("skills", []):
                professional.add(skill)

        elif platform == "company":
            signals = data.get("signals", {})
            for indicator in signals.get("growth_indicators", []):
                pain_points.add(indicator)

    # Technical jargon → professional interests
    for term in fingerprint.technical_jargon:
        professional.add(term)

    return {
        "professional": sorted(professional)[:15],
        "personal": sorted(personal)[:10],
        "pain_points": sorted(pain_points)[:10],
    }


def _build_engagement_style(scrape_results: List[Dict]) -> Dict:
    """Derive preferred platforms and engagement patterns."""
    platform_activity = {}
    response_patterns = []

    for result in scrape_results:
        platform = result.get("platform", "")
        data = result.get("data", {})

        if not result.get("success", True):
            continue

        if platform == "twitter":
            analysis = data.get("analysis", {})
            tweet_count = analysis.get("tweet_count", 0)
            platform_activity["twitter"] = {
                "activity_level": "high" if tweet_count > 10 else "moderate" if tweet_count > 3 else "low",
                "tweet_count": tweet_count,
                "reply_ratio": analysis.get("reply_ratio", 0),
            }
            if analysis.get("reply_ratio", 0) > 0.3:
                response_patterns.append("Active in Twitter conversations")

        elif platform == "linkedin":
            engagement = data.get("engagement", {})
            post_count = engagement.get("post_count", 0)
            platform_activity["linkedin"] = {
                "activity_level": "high" if post_count > 5 else "moderate" if post_count > 1 else "low",
                "post_count": post_count,
            }
            if post_count > 3:
                response_patterns.append("Regular LinkedIn poster — engage via comments")

        elif platform == "github":
            engagement = data.get("open_source_engagement", {})
            platform_activity["github"] = {
                "activity_level": engagement.get("tier", "unknown"),
                "engagement_score": engagement.get("score", 0),
            }
            if engagement.get("score", 0) > 50:
                response_patterns.append("Active OSS contributor — technical conversations welcome")

    # Rank preferred platforms by activity
    ranked = sorted(
        platform_activity.items(),
        key=lambda x: {"high": 3, "active": 3, "elite": 4, "moderate": 2, "casual": 1, "low": 0}.get(
            x[1].get("activity_level", "low"), 0
        ),
        reverse=True,
    )

    return {
        "preferred_platforms": [p for p, _ in ranked],
        "platform_details": platform_activity,
        "response_patterns": response_patterns or ["Insufficient data for pattern detection"],
        "best_time_to_contact": "Weekday mornings (inferred from general B2B patterns)",
    }
