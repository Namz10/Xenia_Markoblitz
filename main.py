"""
OSINT Persona Intelligence System — CLI entry point & parallel orchestrator.

Usage:
    python main.py --linkedin "https://linkedin.com/in/username" \
                   --twitter "handle" \
                   --github "username" \
                   --company "Company Name"

All scrapers run in parallel with 15-second hard timeouts.
Pipeline: Scrape → Dedup → NLP → Social Proof → Persona Synthesis → SQLite → JSON
"""

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

# ── Project imports ──────────────────────────────────────────────────────────
from config import OUTPUT_DIR, SCRAPER_TIMEOUT
import database as db
from scrapers.github_scraper import GitHubScraper
from scrapers.company_scraper import CompanyScraper
from scrapers.apify_scraper import ApifyScraper
from analysis.deduplication import build_corpus
from analysis.nlp_pipeline import analyse_text
from analysis.social_proof import mine_social_proof
from synthesis.persona import synthesise_persona, store_persona
from synthesis.outreach_engine import OutreachEngine

# Enhanced Pipeline Import
from pipeline.runner import run_enhanced_pipeline

# ── Logging Setup ────────────────────────────────────────────────────────────

# Handle Windows Unicode encoding issues for console output
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("osint")


# ═══════════════════════════════════════════════════════════════════════════════
# ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════

async def run_pipeline(
    linkedin_url: str = "",
    twitter_handle: str = "",
    github_username: str = "",
    company_name: str = "",
    **kwargs,
) -> dict:
    """
    Main pipeline — runs all scrapers in parallel, then processes results
    through deduplication, NLP, social proof mining, and persona synthesis.
    """
    # ── 1. Initialize database ───────────────────────────────────────────
    logger.info("Initialising database...")
    db.init_db()

    # ── 2. Launch scrapers in parallel ───────────────────────────────────
    logger.info("Launching scrapers in parallel (timeout: %ds each)...", SCRAPER_TIMEOUT)

    tasks = []
    scraper_map = {}

    if github_username:
        scraper = GitHubScraper()
        tasks.append(scraper.scrape(github_username))
        scraper_map["github"] = github_username
        logger.info("  → GitHub: %s", github_username)

    if company_name:
        scraper = CompanyScraper()
        tasks.append(scraper.scrape(company_name))
        scraper_map["company"] = company_name
        logger.info("  → Company: %s", company_name)

    # ── 2b. Apify Scrapers (Primary for LinkedIn/Twitter) ────────────────
    apify = ApifyScraper()
    if linkedin_url:
        tasks.append(apify.scrape_linkedin(linkedin_url))
        scraper_map["linkedin"] = linkedin_url
        logger.info("  → LinkedIn (Apify): %s", linkedin_url)
    if twitter_handle:
        tasks.append(apify.scrape_twitter(twitter_handle))
        scraper_map["twitter"] = twitter_handle
        logger.info("  → Twitter (Apify): @%s", twitter_handle)

    if not tasks:
        logger.error("No targets provided. Use --help for usage.")
        return {}

    # Run all scrapers concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Convert to dict format and handle exceptions
    scrape_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error("Scraper exception: %s", result)
            scrape_results.append({
                "platform": list(scraper_map.keys())[i],
                "success": False,
                "error": str(result),
                "data": {},
                "raw_text": "",
            })
        else:
            result_dict = result.to_dict()
            status = "✓" if result_dict.get("success") else "✗"
            logger.info("  %s %s scraper completed", status, result_dict.get("platform", "?"))
            scrape_results.append(result_dict)

    # ── 3. Build deduplicated corpus ─────────────────────────────────────
    logger.info("Building deduplicated corpus...")
    corpus = build_corpus(scrape_results)
    logger.info(
        "  Corpus: %d entries, %d chars, %d duplicates removed",
        corpus.total_entries, corpus.total_chars, corpus.dedup_removed,
    )

    # ── 4. NLP linguistic fingerprinting ─────────────────────────────────
    logger.info("Running linguistic analysis...")
    fingerprint = analyse_text(corpus.combined_text)
    logger.info(
        "  Formality: %.1f/100 | Words: %d | Sentences: %d",
        fingerprint.formality_score, fingerprint.total_words, fingerprint.total_sentences,
    )

    # ── 5. Social proof mining ───────────────────────────────────────────
    logger.info("Mining social proof intelligence...")

    # Get basic info for social proof queries
    target_name = ""
    target_role = ""
    for r in scrape_results:
        if r.get("success"):
            profile = r.get("data", {}).get("profile", {})
            target_name = target_name or profile.get("name", "")
            target_role = target_role or profile.get("headline", "")

    social_proof = mine_social_proof(
        scrape_results=scrape_results,
        target_name=target_name,
        target_role=target_role,
        target_company=company_name,
    )
    proof_count = sum(len(v) for v in social_proof.values() if isinstance(v, list))
    logger.info("  Found %d social proof signals", proof_count)

    # ── 6. Persona synthesis ─────────────────────────────────────────────
    logger.info("Synthesising persona profile...")
    persona = synthesise_persona(
        scrape_results=scrape_results,
        fingerprint=fingerprint,
        social_proof=social_proof,
        corpus_stats={
            "total_entries": corpus.total_entries,
            "total_chars": corpus.total_chars,
            "dedup_removed": corpus.dedup_removed,
            "platforms": list(corpus.platform_texts.keys()),
        },
    )

    # ── 8. Generate Outreach (Optional) ──────────────────────────────────
    outreach_result = None
    if kwargs.get("generate_outreach"):
        logger.info("Generating personalized outreach...")
        engine = OutreachEngine()
        outreach_result = engine.generate(persona)
        persona["outreach"] = outreach_result
        if outreach_result["success"]:
            logger.info("  Outreach message generated successfully")
        else:
            logger.warning("  Outreach generation failed: %s", outreach_result.get("error"))

    # ── 6.5 Enhanced Persona Pipeline (V2) ──────────────────────────────
    logger.info("Running enhanced pipeline (v2)...")
    try:
        enhanced_result = run_enhanced_pipeline(scrape_results, enable_chroma=True)
        persona_v2 = enhanced_result["persona"]
        stages_v2 = enhanced_result["stages"]
        logger.info("  Enhanced pipeline complete (Seniority: %s)", persona_v2.seniority)
    except Exception as e:
        logger.error("  Enhanced pipeline failed: %s", e)
        persona_v2 = None
        stages_v2 = {"status": "error", "reason": str(e)}

    # ── 7. Store in SQLite ───────────────────────────────────────────────
    logger.info("Storing persona in database...")
    persona_id = store_persona(persona, scrape_results)
    persona["metadata"]["persona_id"] = persona_id
    logger.info("  Stored with ID: %d", persona_id)

    # ── 9. Save JSON output ──────────────────────────────────────────────
    name_slug = (persona.get("basic_info", {}).get("name", "unknown")
                 .lower().replace(" ", "_")[:30])
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    output_file = OUTPUT_DIR / f"persona_{name_slug}_{timestamp}.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(persona, f, indent=2, ensure_ascii=False, default=str)

    logger.info("  Output saved: %s", output_file)

    # Save V2 JSON if available
    if persona_v2:
        output_file_v2 = OUTPUT_DIR / f"persona_v2_{name_slug}_{timestamp}.json"
        with open(output_file_v2, "w", encoding="utf-8") as f:
            f.write(persona_v2.model_dump_json(indent=2))
        logger.info("  Enhanced V2 Output saved: %s", output_file_v2)

    return {
        "persona": persona,
        "persona_v2": persona_v2,
        "outreach": outreach_result,
        "v2_stages": stages_v2
    }


# ═══════════════════════════════════════════════════════════════════════════════
# PRETTY PRINTER
# ═══════════════════════════════════════════════════════════════════════════════

def print_persona(persona: dict):
    """Pretty-print the persona profile to console."""
    if not persona:
        return

    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    MAGENTA = "\033[95m"
    RESET = "\033[0m"
    DIM = "\033[2m"

    basic = persona.get("basic_info", {})
    fp = persona.get("linguistic_fingerprint", {})
    interests = persona.get("interests_clusters", {})
    proof = persona.get("social_proof_intel", {})
    engagement = persona.get("engagement_style", {})

    print(f"\n{'═' * 72}")
    print(f"{BOLD}{CYAN}  PERSONA INTELLIGENCE REPORT{RESET}")
    print(f"{'═' * 72}")

    # Basic Info
    print(f"\n{BOLD}  👤 BASIC INFO{RESET}")
    print(f"  {'─' * 40}")
    for key in ["name", "role", "company", "tenure", "location"]:
        val = basic.get(key, "")
        if val:
            print(f"  {key.title():.<20} {GREEN}{val}{RESET}")

    # Linguistic Fingerprint
    print(f"\n{BOLD}  📊 LINGUISTIC FINGERPRINT{RESET}")
    print(f"  {'─' * 40}")
    formality = fp.get("formality_score", 0)
    bar_len = int(formality / 5)
    bar = "█" * bar_len + "░" * (20 - bar_len)
    label = "Formal" if formality > 60 else "Neutral" if formality > 40 else "Casual"
    print(f"  Formality: [{YELLOW}{bar}{RESET}] {formality}/100 ({label})")
    print(f"  Avg sentence length: {fp.get('avg_sentence_length', 0)} words")

    nouns = fp.get("top_nouns", [])
    if nouns:
        print(f"  Top nouns: {MAGENTA}{', '.join(nouns[:8])}{RESET}")
    verbs = fp.get("top_verbs", [])
    if verbs:
        print(f"  Top verbs: {MAGENTA}{', '.join(verbs[:6])}{RESET}")

    jargon = fp.get("technical_jargon", [])
    if jargon:
        print(f"  Tech jargon: {CYAN}{', '.join(jargon[:6])}{RESET}")

    # Interest Clusters
    print(f"\n{BOLD}  🎯 INTEREST CLUSTERS{RESET}")
    print(f"  {'─' * 40}")
    for cluster, items in interests.items():
        if items:
            print(f"  {cluster}: {GREEN}{', '.join(items[:6])}{RESET}")

    # Social Proof Intel
    print(f"\n{BOLD}  🔍 SOCIAL PROOF INTELLIGENCE{RESET}")
    print(f"  {'─' * 40}")
    for category, entries in proof.items():
        if entries:
            print(f"  {YELLOW}{category}:{RESET}")
            for entry in (entries if isinstance(entries, list) else [])[:3]:
                insight = entry.get("insight", str(entry))
                print(f"    • {insight[:80]}")

    # Engagement Style
    print(f"\n{BOLD}  📡 ENGAGEMENT STYLE{RESET}")
    print(f"  {'─' * 40}")
    platforms = engagement.get("preferred_platforms", [])
    if platforms:
        print(f"  Preferred: {CYAN}{', '.join(platforms)}{RESET}")
    for pattern in engagement.get("response_patterns", [])[:3]:
        print(f"    • {pattern}")

    # Quality markers
    print(f"\n{BOLD}  ✅ QUALITY MARKERS{RESET}")
    print(f"  {'─' * 40}")
    meta = persona.get("metadata", {})
    platforms_scraped = meta.get("platforms_scraped", [])
    corpus = meta.get("corpus_stats", {})
    print(f"  Platforms scraped: {', '.join(platforms_scraped)}")
    print(f"  Corpus: {corpus.get('total_entries', 0)} entries, "
          f"{corpus.get('total_chars', 0)} chars")
    print(f"  Generated: {meta.get('generated_at', 'N/A')}")

    print(f"\n{'═' * 72}\n")


# ═══════════════════════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="OSINT Persona Intelligence System — B2B social proof mining & persona synthesis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --github torvalds --company "Linux Foundation"
  python main.py --linkedin "https://linkedin.com/in/satyanadella" --company "Microsoft"
  python main.py --twitter elonmusk --github elonmusk --company "Tesla"
  python main.py --all --linkedin "url" --twitter "handle" --github "user" --company "Corp"
        """,
    )
    parser.add_argument("--linkedin", default="", help="LinkedIn profile URL")
    parser.add_argument("--twitter", default="", help="Twitter/X handle (with or without @)")
    parser.add_argument("--github", default="", help="GitHub username")
    parser.add_argument("--company", default="", help="Company name")
    parser.add_argument("--json-only", action="store_true", help="Output raw JSON only (no pretty print)")
    parser.add_argument("--outreach", action="store_true", help="Generate personalized outreach message")
    parser.add_argument("--timeout", type=int, default=SCRAPER_TIMEOUT, help="Scraper timeout in seconds")
    return parser.parse_args()


def main():
    args = parse_args()

    if not any([args.linkedin, args.twitter, args.github, args.company]):
        print("Error: At least one target must be provided.")
        print("Run: python main.py --help")
        sys.exit(1)

    # Override timeout if specified
    if args.timeout != SCRAPER_TIMEOUT:
        import config
        config.SCRAPER_TIMEOUT = args.timeout

    print(f"\n{'═' * 72}")
    print(f"  OSINT PERSONA INTELLIGENCE SYSTEM")
    print(f"  Starting pipeline at {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'═' * 72}\n")

    # Run the async pipeline
    result = asyncio.run(run_pipeline(
        linkedin_url=args.linkedin,
        twitter_handle=args.twitter,
        github_username=args.github,
        company_name=args.company,
        generate_outreach=args.outreach
    ))

    if not result:
        print("\nPipeline produced no results. Check logs above for errors.")
        sys.exit(1)

    if args.json_only:
        print(json.dumps(result, indent=2, default=str))
    else:
        print_persona(result["persona"])
        if args.outreach and result["outreach"]:
            outreach = result["outreach"]
            if outreach["success"]:
                print(f"{'═' * 72}")
                print(f"\033[1m\033[96m  PERSONALIZED OUTREACH MESSAGE\033[0m")
                print(f"{'═' * 72}\n")
                print(outreach["outreach_message"])
                print(f"\n{'═' * 72}")
                print(f"\033[1m  REASONING SUMMARY\033[0m")
                print(f"{'─' * 40}")
                for point in outreach["reasoning_summary"]:
                    print(f"  • {point}")
                print(f"{'═' * 72}\n")
            else:
                print(f"\n\033[91mOutreach generation failed: {outreach.get('error')}\033[0m")
                if "missing_signals" in outreach:
                    print(f"Missing signals: {', '.join(outreach['missing_signals'])}")


if __name__ == "__main__":
    main()
