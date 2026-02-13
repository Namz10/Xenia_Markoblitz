"""
Mock Data Generator — fallback when all scrapers fail.

Generates a realistic, randomized CleanedProfile so the full pipeline
can execute end-to-end even without internet.  Every generated profile
is flagged with is_mock=True so downstream code can distinguish.

The pool contains diverse roles, companies, and bios — nothing is
hardcoded to a single persona.
"""

from __future__ import annotations

import random
from typing import List

from pipeline.schemas import CleanedProfile, TextSample


# ─── Mock Data Pool ──────────────────────────────────────────────────────────

_PROFILES = [
    {
        "name": "Arjun Mehta",
        "role": "Senior ML Engineer",
        "company": "DeepSignal AI",
        "location": "Bengaluru, India",
        "twitter_handle": "@arjun_ml",
        "github_username": "arjunmehta",
        "bios": [
            "Building production ML systems. Previously at Flipkart AI Lab.",
            "Transformer whisperer. Love breaking things in prod.",
        ],
        "tweets": [
            "ngl fine-tuning LoRA on 8GB VRAM is peak engineering 🔥",
            "just shipped our embeddings pipeline - 3x faster inference tbh",
            "achha bhai, koi batao why ONNX runtime is still this buggy 🤦",
        ],
    },
    {
        "name": "Sarah Chen",
        "role": "VP of Product",
        "company": "ScaleFlow Inc.",
        "location": "San Francisco, CA",
        "linkedin_url": "https://linkedin.com/in/sarahchen",
        "bios": [
            "Product leader focused on developer tools and API-first platforms.",
            "15 years scaling B2B SaaS. Board advisor.",
        ],
        "tweets": [
            "The best PLG motion is one that removes friction, not adds features.",
            "Quarterly planning tip: prioritize outcomes over outputs.",
        ],
    },
    {
        "name": "Priya Agarwal",
        "role": "Founding Engineer",
        "company": "Zephyr Labs",
        "location": "Mumbai, India",
        "github_username": "priyaagarwal",
        "twitter_handle": "@priya_codes",
        "bios": [
            "Yaar full-stack dev with an ML obsession. Hinglish is my programming language.",
            "Building infra that doesn't crash at 3am. Mostly.",
        ],
        "tweets": [
            "bhai aaj ka deploy bohot smooth tha, no rollback needed 🚀",
            "kya scene hai with Rust async? anyone migrated from Go?",
            "lowkey obsessed with htmx right now ngl",
        ],
    },
    {
        "name": "James Okoye",
        "role": "Data Science Lead",
        "company": "Nexus Analytics",
        "location": "Lagos, Nigeria",
        "linkedin_url": "https://linkedin.com/in/jamesokoye",
        "github_username": "jokoye",
        "bios": [
            "Leading a team of data scientists building real-time fraud detection.",
            "PhD in Applied Mathematics. NLP + Graph Neural Networks.",
        ],
        "tweets": [
            "Published our paper on temporal graph attention for fraud at scale.",
            "Furthermore, the incorporation of spectral methods has yielded promising results #research",
        ],
    },
    {
        "name": "Lisa Romanova",
        "role": "Junior DevOps Engineer",
        "company": "CloudPeak",
        "location": "Berlin, Germany",
        "github_username": "lisaromdev",
        "bios": [
            "Learning Kubernetes the hard way. Terraform enthusiast.",
        ],
        "tweets": [
            "omg finally got cert-manager to work!! 🎉🎉",
            "yo does anyone have a good helm chart for prometheus? pls help lol",
            "istg if this pipeline breaks one more time 😭",
        ],
    },
]


def generate_mock_profile() -> CleanedProfile:
    """
    Generate a realistic, randomized CleanedProfile from the mock pool.

    Returns
    -------
    CleanedProfile  with is_mock=True
    """
    mock = random.choice(_PROFILES)

    text_samples: List[TextSample] = []

    # Add bio samples
    for bio in mock.get("bios", []):
        text_samples.append(TextSample(
            text=bio,
            platform="twitter" if mock.get("twitter_handle") else "linkedin",
            source_type="bio",
        ))

    # Add tweets
    for tweet in mock.get("tweets", []):
        text_samples.append(TextSample(
            text=tweet,
            platform="twitter",
            source_type="tweet",
        ))

    combined = " ".join(s.text for s in text_samples)

    platforms: List[str] = []
    if mock.get("twitter_handle"):
        platforms.append("twitter")
    if mock.get("github_username"):
        platforms.append("github")
    if mock.get("linkedin_url"):
        platforms.append("linkedin")

    return CleanedProfile(
        name=mock["name"],
        role=mock.get("role", ""),
        company=mock.get("company", ""),
        location=mock.get("location", ""),
        linkedin_url=mock.get("linkedin_url", ""),
        twitter_handle=mock.get("twitter_handle", ""),
        github_username=mock.get("github_username", ""),
        text_samples=text_samples,
        combined_text=combined,
        total_chars=len(combined),
        platforms_present=platforms,
        language_hint="en",
        is_mock=True,
    )
