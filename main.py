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
from services.llm_service import get_llm_service

# ── Project imports ──────────────────────────────────────────────────────────
from config import OUTPUT_DIR, SCRAPER_TIMEOUT
import database as db
from scrapers.github_scraper import GitHubScraper
from scrapers.linkedin_scraper import LinkedInScraper
from scrapers.twitter_scraper import TwitterScraper
from scrapers.company_scraper import CompanyScraper
from scrapers.apify_scraper import ApifyScraper
from analysis.manual_linkedin import build_manual_linkedin_scrape
from synthesis.persona import store_persona

# Enhanced Pipeline Import
from pipeline.runner import run_enhanced_pipeline
from pipeline.ocr_parser import replace_linkedin_scraper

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

def _merge_ocr_with_linkedin(linkedin_data: dict, ocr_results: dict) -> dict:
    """Merges OCR results into LinkedIn data structure."""
    merged = linkedin_data.copy()
    
    # Override with OCR data if present and more complete
    ocr_mapping = {
        "name": "name",
        "role": "current_role",
        "company": "current_company",
        "location": "location",
        "about": "about",
        "experience_summary": "experiences",
        "education": "education",
        "skills": "skills"
    }
    
    for scraper_key, ocr_key in ocr_mapping.items():
        ocr_value = ocr_results.get(ocr_key)
        if ocr_value:
            if isinstance(ocr_value, str) and len(ocr_value) > len(str(merged.get(scraper_key, ""))):
                merged[scraper_key] = ocr_value
            elif isinstance(ocr_value, list):
                existing = merged.get(scraper_key, [])
                if isinstance(existing, list):
                    merged[scraper_key] = list(set(existing + [json.dumps(e) if isinstance(e, dict) else e for e in ocr_value]))
                    # Note: Simplified de-dupe for dicts
                    merged[scraper_key] = [json.loads(e) if isinstance(e, str) and e.startswith('{') else e for e in merged[scraper_key]]
                else:
                    merged[scraper_key] = ocr_value
    
    # Merge posts
    if ocr_results.get("posts"):
        existing_posts = merged.get("posts", "")
        ocr_posts = "\n\n".join(ocr_results["posts"])
        merged["posts"] = f"{existing_posts}\n\n{ocr_posts}".strip()
    
    return merged


def _create_minimal_persona(linkedin_data: dict) -> "PersonaProfile":
    """Fallback minimal persona if pipeline completely fails."""
    from pipeline.schemas import PersonaProfile, CommunicationPreferences
    
    logger.warning("Creating minimal fallback persona")
    
    return PersonaProfile(
        name=linkedin_data.get("name", "Unknown"),
        role=linkedin_data.get("role", "Professional"),
        company=linkedin_data.get("company", ""),
        location=linkedin_data.get("location", ""),
        seniority="Unknown",
        industry="",
        professional_interests=[],
        technical_jargon=[],
        outreach_hooks=[],
        experiences=[], # v2 uses plural 'experiences'
        communication=CommunicationPreferences(
            formality_score=50.0,
            emoji_style="none",
            slang_style="none",
            hinglish_detected=False,
            preferred_channel_tones={}
        ),
        tone_mirroring_guide="Professional tone"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════

async def run_pipeline(
    linkedin_url: str = "",
    twitter_handle: str = "",
    github_username: str = "",
    company_name: str = "",
    linkedin_text: str = "",
    recipient_post: str = "",
    ocr_screenshots: list = None,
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

    # ── 2a. Native Scrapers (GitHub, Company, LinkedIn, Twitter) ────────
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
    
    # Native LinkedIn scraper (search-based)
    if linkedin_url:
        scraper = LinkedInScraper()
        tasks.append(scraper.scrape(linkedin_url))
        scraper_map["linkedin_native"] = linkedin_url
        logger.info("  → LinkedIn (Native): %s", linkedin_url)
    
    # Native Twitter scraper (syndication API + Nitter)
    if twitter_handle:
        scraper = TwitterScraper()
        tasks.append(scraper.scrape(twitter_handle))
        scraper_map["twitter_native"] = twitter_handle
        logger.info("  → Twitter (Native): @%s", twitter_handle)

    # ── 2b. Apify Scrapers (Enrichment layer) ────────────────────────────
    apify = ApifyScraper()
    if linkedin_url:
        tasks.append(apify.scrape_linkedin(linkedin_url))
        scraper_map["linkedin_apify"] = linkedin_url
        logger.info("  → LinkedIn (Apify enrichment): %s", linkedin_url)
    if twitter_handle:
        tasks.append(apify.scrape_twitter(twitter_handle))
        scraper_map["twitter_apify"] = twitter_handle
        logger.info("  → Twitter (Apify enrichment): @%s", twitter_handle)

    if not tasks:
        logger.error("No targets provided. Use --help for usage.")
        return {}

    # Run all scrapers concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Convert to dict format and handle exceptions
    scrape_results = []
    scraper_names = list(scraper_map.keys())
    
    logger.info("─" * 60)
    logger.info("SCRAPER RESULTS SUMMARY")
    logger.info("─" * 60)
    
    for i, result in enumerate(results):
        scraper_name = scraper_names[i] if i < len(scraper_names) else f"scraper_{i}"
        
        if isinstance(result, Exception):
            logger.error("✗ %s FAILED (Exception)", scraper_name.upper())
            logger.error("  └─ Error: %s", str(result)[:200])
            scrape_results.append({
                "platform": scraper_name,
                "success": False,
                "error": str(result),
                "data": {},
                "raw_text": "",
            })
        else:
            result_dict = result.to_dict()
            success = result_dict.get("success", False)
            platform = result_dict.get("platform", scraper_name)
            
            if success:
                # Extract key data for debug summary
                data = result_dict.get("data", {})
                profile = data.get("profile", {})
                raw_text_len = len(result_dict.get("raw_text", ""))
                
                logger.info("✓ %s SUCCESS", platform.upper())
                
                # Show what was extracted
                extracted = []
                if profile.get("name"):
                    extracted.append(f"name='{profile['name']}'")
                if profile.get("role") or profile.get("title"):
                    role = profile.get("role") or profile.get("title")
                    extracted.append(f"role='{role}'")
                if profile.get("company"):
                    extracted.append(f"company='{profile['company']}'")
                if raw_text_len > 0:
                    extracted.append(f"text={raw_text_len} chars")
                
                # Platform-specific data
                if platform == "github":
                    repos = data.get("repositories", [])
                    if repos:
                        extracted.append(f"repos={len(repos)}")
                elif platform == "linkedin":
                    posts = data.get("posts", [])
                    if posts:
                        extracted.append(f"posts={len(posts)}")
                elif platform == "twitter":
                    tweets = data.get("tweets", [])
                    if tweets:
                        extracted.append(f"tweets={len(tweets)}")
                
                if extracted:
                    logger.info("  └─ Extracted: %s", ", ".join(extracted))
                else:
                    logger.warning("  └─ ⚠ No data extracted (empty result)")
            else:
                error = result_dict.get("error", "Unknown error")
                logger.error("✗ %s FAILED", platform.upper())
                logger.error("  └─ Reason: %s", error[:200])
            
            scrape_results.append(result_dict)
    
    logger.info("─" * 60)
    successful = sum(1 for r in scrape_results if r.get("success"))
    logger.info("Total: %d/%d scrapers successful", successful, len(scrape_results))
    logger.info("─" * 60)

    # ── 2c. Process OCR & Manual LinkedIn Input ────────────────────────────
    if ocr_screenshots or linkedin_text:
        logger.info("Processing manual/OCR inputs with LLM Parser...")
        llm_service = get_llm_service()
        
        # 1. Initialize result container
        manual_result = build_manual_linkedin_scrape(linkedin_text or "OCR Consolidated Input")
        manual_result["platform"] = "linkedin_manual"
        manual_result["metadata"]["source"] = "manual_ocr"
        
        # 2. Extract and combine all OCR text
        combined_ocr_text = []
        screenshots_to_process = ocr_screenshots or []
        for shot in screenshots_to_process:
            raw_text = shot.get("raw_text") or shot.get("text", "")
            if raw_text:
                combined_ocr_text.append(raw_text)
        
        ocr_blob = "\n\n".join(combined_ocr_text)
        if linkedin_text:
            ocr_blob = f"{linkedin_text}\n\n{ocr_blob}".strip()
            
            # 3. Use LLM OCR Parser for structured extraction
        if ocr_blob.strip():
            logger.info("  → Calling LLM for structured OCR parsing...")
            structured_ocr = replace_linkedin_scraper(ocr_blob, llm_service)
            
            # CRITICAL FIX: Ensure ALL fields from parser are preserved in data
            # Use structured_ocr as the base, then add legacy nested structures
            manual_result["data"] = structured_ocr.copy()
            
            # Ensure nested structures required by DataCleaner identity extraction exist
            manual_result["data"]["profile"] = {
                "name": structured_ocr.get("name", ""),
                "role": structured_ocr.get("role", ""),
                "company": structured_ocr.get("company", ""),
                "location": structured_ocr.get("location", ""),
                "about": structured_ocr.get("about", "")
            }
            
            # explicit ocr_identity for high-priority extraction in DataCleaner
            manual_result["data"]["ocr_identity"] = {
                "name": structured_ocr.get("name", ""),
                "role": structured_ocr.get("role", ""),
                "company": structured_ocr.get("company", "")
            }
            
            manual_result["data"]["source"] = "manual_ocr"
            manual_result["raw_text"] = ocr_blob
            manual_result["success"] = True
            
            scrape_results.append(manual_result)
            
            logger.info("✓ OCR parsed profile for: %s", structured_ocr.get("name", "Unknown"))
            logger.info("  └─ Skills found: %d", len(structured_ocr.get("skills", [])))

    # ── 2d. Recipient Post (Tone Sample Only) ──────────────────────────────
    if recipient_post:
        post_result = {
            "platform": "manual_input",
            "success": True,
            "data": {},
            "raw_text": recipient_post,
            "metadata": {
                "source_type": "tone_sample",
                "platform": "recipient_post"
            }
        }
        scrape_results.append(post_result)
        logger.info("✓ RECIPIENT_POST integrated into pipeline (Tone Sample)")

    # ── 3. STREAMLINED PIPELINE (V2 ONLY) ──────────────────────────────────
    logger.info("🚀 Starting ENHANCED pipeline (V1 removed)")
    
    try:
        # Run Enhanced V2 Pipeline
        enhanced_result = run_enhanced_pipeline(scrape_results, enable_chroma=True)
        persona_v2 = enhanced_result["persona"]
        stages_v2 = enhanced_result["stages"]
        
        # Convert Pydantic model to dict for compatibility with legacy storage/outreach
        persona = persona_v2.model_dump()
        # Add metadata expected by existing downstream code
        if "metadata" not in persona:
            persona["metadata"] = {
                "generated_at": datetime.utcnow().isoformat(),
                "persona_id": None
            }
        # Map v2 fields back to v1 structure where needed
        persona["basic_info"] = {
            "name": persona_v2.name,
            "role": persona_v2.role,
            "company": persona_v2.company,
            "location": persona_v2.location,
            "seniority": persona_v2.seniority,
            "industry": persona_v2.industry
        }
        
        logger.info("  ✓ Enhanced pipeline complete (Seniority: %s)", persona_v2.seniority)
        
    except Exception as e:
        logger.error("  ❌ Enhanced pipeline failed: %s", e)
        # Fallback to minimal persona
        persona_v2 = _create_minimal_persona({}) # Use empty dict for fallback
        persona = persona_v2.model_dump()
        persona["metadata"] = {"generated_at": datetime.utcnow().isoformat()}
        persona["basic_info"] = {"name": persona_v2.name, "role": persona_v2.role}
        stages_v2 = {"status": "error", "reason": str(e)}

    # ── 4. Generate LLM-Powered Outreach (Optional) ────────────────────────
    outreach_result = None
    if kwargs.get("generate_outreach"):
        from services.message_generator import generate_outreach_messages
        from services.llm_service import OllamaUnavailableError, OllamaGenerationError

        user_context = {
            "your_name": kwargs.get("user_name", ""),
            "your_company": kwargs.get("user_company", ""),
            "pitch": kwargs.get("pitch", ""),
        }

        logger.info("Generating LLM-powered outreach messages...")
        try:
            # Always use v2 persona (Pydantic model) for generator
            outreach_result = generate_outreach_messages(
                persona_profile=persona_v2,
                user_context=user_context,
            )
            persona["outreach"] = outreach_result
            logger.info(
                "  ✓ Messages generated for: %s",
                ", ".join(outreach_result.get("messages", {}).keys()),
            )
        except Exception as e:
            logger.error("  ✗ Outreach generation failed: %s", e)
            outreach_result = {"success": False, "error": str(e)}

    # ── 5. Store and Output ───────────────────────────────────────────────
    logger.info("Storing persona in database...")
    persona_id = store_persona(persona, scrape_results)
    persona["metadata"]["persona_id"] = persona_id
    
    # Save JSON files
    name_slug = persona_v2.name.lower().replace(" ", "_")[:30] or "unknown"
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    
    # Save V2 JSON (Primary)
    output_file_v2 = OUTPUT_DIR / f"persona_v2_{name_slug}_{timestamp}.json"
    with open(output_file_v2, "w", encoding="utf-8") as f:
        f.write(persona_v2.model_dump_json(indent=2))
        
    # Also save V1-compatible JSON for existing tools
    output_file_v1 = OUTPUT_DIR / f"persona_{name_slug}_{timestamp}.json"
    with open(output_file_v1, "w", encoding="utf-8") as f:
        json.dump(persona, f, indent=2, default=str)

    if outreach_result and outreach_result.get("success"):
        messages_file = OUTPUT_DIR / f"messages_{name_slug}_{timestamp}.json"
        with open(messages_file, "w", encoding="utf-8") as f:
            json.dump(outreach_result, f, indent=2, default=str)
        
        # Store in database
        try:
            from services.message_generator import store_messages
            store_messages(outreach_result, persona_id=persona_id)
        except Exception as e:
            logger.warning("  Could not store messages in DB: %s", e)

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
    parser.add_argument("--linkedin-text", default="", help="Manual LinkedIn text (fallback if scraper fails)")
    parser.add_argument("--recipient-post", default="", help="Recent post from recipient (for tone extraction)")
    parser.add_argument("--twitter", default="", help="Twitter/X handle (with or without @)")
    parser.add_argument("--github", default="", help="GitHub username")
    parser.add_argument("--company", default="", help="Company name")
    parser.add_argument("--json-only", action="store_true", help="Output raw JSON only (no pretty print)")
    parser.add_argument("--outreach", action="store_true", help="Generate LLM-powered outreach messages")
    parser.add_argument("--timeout", type=int, default=SCRAPER_TIMEOUT, help="Scraper timeout in seconds")
    # LLM outreach context
    parser.add_argument("--user-name", default="", help="Your name (for outreach messages)")
    parser.add_argument("--user-company", default="", help="Your company (for outreach messages)")
    parser.add_argument("--pitch", default="", help="What you're offering (for outreach messages)")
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
        linkedin_text=args.linkedin_text,
        recipient_post=args.recipient_post,
        twitter_handle=args.twitter,
        github_username=args.github,
        company_name=args.company,
        generate_outreach=args.outreach,
        user_name=args.user_name,
        user_company=args.user_company,
        pitch=args.pitch,
        ocr_screenshots=None # CLI support for list JSON not implemented, relies on manual_text fallback
    ))

    if not result:
        print("\nPipeline produced no results. Check logs above for errors.")
        sys.exit(1)

    if args.json_only:
        print(json.dumps(result, indent=2, default=str))
    else:
        print_persona(result["persona"])
        if args.outreach and result.get("outreach"):
            outreach = result["outreach"]
            if outreach.get("success") and "messages" in outreach:
                BOLD = "\033[1m"
                CYAN = "\033[96m"
                GREEN = "\033[92m"
                YELLOW = "\033[93m"
                RESET = "\033[0m"
                DIM = "\033[2m"

                print(f"\n{'═' * 72}")
                print(f"{BOLD}{CYAN}  LLM-GENERATED OUTREACH MESSAGES{RESET}")
                print(f"{'═' * 72}")

                for channel, msg in outreach["messages"].items():
                    print(f"\n{BOLD}{GREEN}  📨 {channel.upper()}{RESET}")
                    print(f"  {'─' * 40}")
                    if msg.get("subject"):
                        print(f"  {YELLOW}Subject:{RESET} {msg['subject']}")
                        print()
                    print(f"  {msg['body']}")
                    print(f"\n  {DIM}[{msg['word_count']} words]{RESET}")

                meta = outreach.get("metadata", {})
                print(f"\n{'═' * 72}")
                print(f"  {DIM}Model: {meta.get('model', '?')} | "
                      f"Temp: {meta.get('temperature', '?')}{RESET}")
                print(f"{'═' * 72}\n")
            else:
                print(f"\n\033[91m❌ Outreach generation failed: {outreach.get('error', 'Unknown error')}\033[0m")


if __name__ == "__main__":
    main()
