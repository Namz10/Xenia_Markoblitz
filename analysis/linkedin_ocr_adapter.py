"""
LinkedIn OCR Adapter — bridges screenshot OCR output into the existing
manual_linkedin processor.

Returns the EXACT same ScrapeResult-compatible dict structure that
build_manual_linkedin_scrape produces, so it slots transparently into
the deduplication → NLP → persona pipeline.
"""

import logging
from typing import Dict, Optional

from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot
from analysis.manual_linkedin import build_manual_linkedin_scrape

logger = logging.getLogger(__name__)


def process_linkedin_ocr(image_path: str) -> Optional[Dict]:
    """
    Run OCR on a LinkedIn screenshot and convert to a ScrapeResult dict.

    Flow:
        1. extract_text_from_linkedin_screenshot(image_path)
        2. If text exists → pass to build_manual_linkedin_scrape
        3. Tag the result as "linkedin_ocr" source
        4. Return the dict, or None if OCR produced nothing

    Args:
        image_path: Path to the LinkedIn screenshot image.

    Returns:
        ScrapeResult-compatible dict (same shape as manual_linkedin output)
        with platform="linkedin_ocr", or None if OCR extraction failed.
    """
    logger.info("Processing LinkedIn screenshot via OCR: %s", image_path)

    # ── Step 1: Extract text ──────────────────────────────────────────────
    extracted_text = extract_text_from_linkedin_screenshot(image_path)

    if not extracted_text or not extracted_text.strip():
        logger.warning(
            "OCR produced no text from screenshot: %s — skipping",
            image_path,
        )
        return None

    logger.info(
        "OCR extracted %d chars from screenshot, passing to manual_linkedin processor",
        len(extracted_text),
    )

    # ── Step 2: Reuse existing manual_linkedin processor ──────────────────
    result = build_manual_linkedin_scrape(extracted_text)

    # ── Step 3: Tag as OCR source (preserves all other fields) ────────────
    result["platform"] = "linkedin_ocr"
    result["metadata"]["source"] = "ocr_screenshot"
    result["metadata"]["image_path"] = image_path

    if result.get("success"):
        logger.info(
            "LinkedIn OCR adapter produced valid result: %d chars",
            result.get("metadata", {}).get("char_count", 0),
        )
    else:
        logger.warning("LinkedIn OCR adapter: manual_linkedin processor returned failure")

    return result
