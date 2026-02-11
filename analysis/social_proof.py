"""
Social Proof Mining Engine — identifies proven engagement approaches
by analysing the target's public interactions and cross-referencing
the knowledge base.
"""

import logging
import re
from collections import Counter
from typing import Any, Dict, List

import database as db

logger = logging.getLogger(__name__)


def mine_social_proof(
    scrape_results: List[Dict],
    target_name: str = "",
    target_role: str = "",
    target_company: str = "",
) -> Dict[str, Any]:
    """
    Run the full social proof mining pipeline.

    Returns:
        {
            "proven_approaches_to_this_person": [...],
            "successful_company_outreach_patterns": [...],
            "role_based_effective_angles": [...],
        }
    """
    proof = {
        "proven_approaches_to_this_person": [],
        "successful_company_outreach_patterns": [],
        "role_based_effective_angles": [],
    }

    # ── 1. Same-person proven approaches ─────────────────────────────────
    proof["proven_approaches_to_this_person"] = _mine_person_approaches(
        scrape_results, target_name
    )

    # ── 2. Same-org peer validation ──────────────────────────────────────
    proof["successful_company_outreach_patterns"] = _mine_company_patterns(
        scrape_results, target_company
    )

    # ── 3. Same-role persona templates ───────────────────────────────────
    proof["role_based_effective_angles"] = _mine_role_templates(
        target_role, target_company
    )

    return proof


# ─── 1. Same Person — Proven Approaches ──────────────────────────────────────

def _mine_person_approaches(
    scrape_results: List[Dict], target_name: str
) -> List[Dict]:
    """
    Analyse comments/replies on the target's posts to identify
    messaging angles that resonated.
    """
    approaches = []

    for result in scrape_results:
        platform = result.get("platform", "")
        data = result.get("data", {})

        if platform == "twitter":
            approaches.extend(_twitter_engagement_signals(data, target_name))
        elif platform == "linkedin":
            approaches.extend(_linkedin_engagement_signals(data, target_name))
        elif platform == "github":
            approaches.extend(_github_engagement_signals(data, target_name))

    return approaches[:10]


def _twitter_engagement_signals(data: Dict, name: str) -> List[Dict]:
    """Extract engagement signals from Twitter data."""
    signals = []
    tweets = data.get("tweets", [])
    analysis = data.get("analysis", {})

    # Find tweets with highest engagement
    for tweet in tweets:
        metrics = tweet.get("metrics", {})
        text = tweet.get("text", "")

        # Parse engagement counts
        like_count = _parse_metric(metrics.get("like", "0"))
        reply_count = _parse_metric(metrics.get("reply", "0"))
        rt_count = _parse_metric(metrics.get("retweet", "0"))

        engagement_total = like_count + reply_count + rt_count

        if engagement_total > 5:
            # Extract the topic / theme
            topic = _extract_topic(text)
            signals.append({
                "platform": "twitter",
                "type": "high_engagement_topic",
                "topic": topic,
                "evidence": text[:200],
                "engagement_score": engagement_total,
                "insight": f"Target engages strongly with content about: {topic}",
            })

    # Reply pattern insights
    if analysis.get("reply_ratio", 0) > 0.4:
        signals.append({
            "platform": "twitter",
            "type": "reply_heavy",
            "insight": "Target actively replies — direct conversation likely effective",
            "evidence": f"Reply ratio: {analysis.get('reply_ratio', 0):.0%}",
        })

    # Hashtag interests
    top_hashtags = analysis.get("top_hashtags", [])
    if top_hashtags:
        signals.append({
            "platform": "twitter",
            "type": "topic_interests",
            "topics": top_hashtags,
            "insight": f"Key interests: {', '.join(top_hashtags[:5])}",
        })

    return signals


def _linkedin_engagement_signals(data: Dict, name: str) -> List[Dict]:
    """Extract engagement signals from LinkedIn data."""
    signals = []
    posts = data.get("recent_posts", [])

    for post in posts:
        text = post.get("text", "")
        engagement_text = post.get("engagement_text", "")

        if text:
            topic = _extract_topic(text)
            signals.append({
                "platform": "linkedin",
                "type": "content_theme",
                "topic": topic,
                "evidence": text[:200],
                "insight": f"Target posts about: {topic} — mention this in outreach",
            })

    # Skills as conversation hooks
    skills = data.get("skills", [])
    if skills:
        signals.append({
            "platform": "linkedin",
            "type": "skill_hooks",
            "skills": skills[:5],
            "insight": f"Reference their expertise in: {', '.join(skills[:3])}",
        })

    return signals


def _github_engagement_signals(data: Dict, name: str) -> List[Dict]:
    """Extract engagement signals from GitHub data."""
    signals = []

    # Top repos as conversation hooks
    top_repos = data.get("top_repos", [])
    for repo in top_repos[:3]:
        if repo.get("stars", 0) > 10:
            signals.append({
                "platform": "github",
                "type": "notable_project",
                "project": repo.get("name", ""),
                "description": repo.get("description", ""),
                "stars": repo.get("stars", 0),
                "insight": f"Reference their project '{repo.get('name')}' — shows genuine interest",
            })

    # Tech stack alignment
    tech_stack = data.get("tech_stack", [])
    if tech_stack:
        signals.append({
            "platform": "github",
            "type": "tech_alignment",
            "tech_stack": tech_stack,
            "insight": f"Core tech: {', '.join(tech_stack[:5])} — align your pitch to this stack",
        })

    return signals


# ─── 2. Same Organization — Peer Validation ──────────────────────────────────

def _mine_company_patterns(
    scrape_results: List[Dict], company: str
) -> List[Dict]:
    """Find patterns from company data and existing DB records."""
    patterns = []

    if not company:
        return patterns

    # Check the knowledge base for past interactions with this company
    similar = db.get_similar_personas(role="", company=company, limit=5)
    for persona in similar:
        patterns.append({
            "type": "past_interaction",
            "persona_name": persona.get("name", ""),
            "role": persona.get("role", ""),
            "insight": f"Previously engaged with {persona.get('name', 'someone')} "
                       f"({persona.get('role', 'N/A')}) at {company}",
        })

    # Extract company-level signals from the company scraper
    for result in scrape_results:
        if result.get("platform") == "company":
            signals = result.get("data", {}).get("signals", {})
            growth = signals.get("growth_indicators", [])
            if growth:
                patterns.append({
                    "type": "company_signals",
                    "indicators": growth,
                    "insight": f"Company signals: {'; '.join(growth)}",
                })

    return patterns


# ─── 3. Same Role — Persona Templates ────────────────────────────────────────

def _mine_role_templates(role: str, company: str = "") -> List[Dict]:
    """Query the knowledge base for proven templates matching this role."""
    templates = []

    if not role:
        return templates

    # Get proven message frameworks
    proven = db.get_proven_templates(role=role, company=company, limit=3)
    for t in proven:
        templates.append({
            "type": "proven_template",
            "framework": t.get("framework_type", ""),
            "success_score": t.get("success_score", 0),
            "template_preview": (t.get("template_text", ""))[:200],
            "from_role": t.get("role", ""),
            "from_company": t.get("company", ""),
        })

    # Also look for similar personas for pattern matching
    similar = db.get_similar_personas(role=role, limit=5)
    role_patterns = Counter()
    for persona in similar:
        if persona.get("role"):
            role_patterns[persona["role"]] += 1

    if role_patterns:
        templates.append({
            "type": "role_distribution",
            "roles_in_db": dict(role_patterns.most_common(5)),
            "insight": f"Found {sum(role_patterns.values())} similar '{role}' personas in knowledge base",
        })

    return templates


# ─── Utility Functions ───────────────────────────────────────────────────────

def _parse_metric(value: str) -> int:
    """Parse engagement metric strings like '1.2K', '500', etc."""
    if not value:
        return 0
    value = value.strip().replace(",", "")
    try:
        if value.endswith("K") or value.endswith("k"):
            return int(float(value[:-1]) * 1000)
        elif value.endswith("M") or value.endswith("m"):
            return int(float(value[:-1]) * 1000000)
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def _extract_topic(text: str) -> str:
    """Simple topic extraction from a text snippet."""
    # Remove URLs, mentions, hashtags
    cleaned = re.sub(r"https?://\S+", "", text)
    cleaned = re.sub(r"@\w+", "", cleaned)
    cleaned = re.sub(r"#(\w+)", r"\1", cleaned)
    cleaned = cleaned.strip()

    # Take first sentence as topic summary
    sentences = re.split(r"[.!?]", cleaned)
    if sentences:
        topic = sentences[0].strip()
        if len(topic) > 100:
            topic = topic[:97] + "..."
        return topic

    return cleaned[:100]
