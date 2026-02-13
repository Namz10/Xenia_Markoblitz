"""
OCR API Wrapper — extends the existing PipelineRequest model with
LinkedIn screenshot support WITHOUT modifying app.py.

Provides:
    - OCRPipelineRequest: PipelineRequest subclass with linkedin_screenshot_path
    - inject_ocr_into_pipeline: helper to run OCR and produce a scrape result
"""

import logging
from typing import Optional, Dict, List

from pydantic import BaseModel
from app import PipelineRequest
from analysis.linkedin_ocr_adapter import process_linkedin_ocr

logger = logging.getLogger(__name__)


class OCRPipelineRequest(PipelineRequest):
    """
    Extended pipeline request supporting LinkedIn screenshot OCR.

    Inherits all fields from PipelineRequest and adds:
        linkedin_screenshot_path: Optional path to a LinkedIn profile screenshot.
    """
    linkedin_screenshot_path: Optional[str] = None


def inject_ocr_into_pipeline(
    request: OCRPipelineRequest,
) -> Optional[Dict]:
    """
    If the request includes a LinkedIn screenshot path, run OCR and return
    a ScrapeResult-compatible dict to append to the pipeline's scrape_results.

    This function is designed to be called by the API layer BEFORE running
    the main pipeline, so the OCR result can be appended to scrape_results.

    Args:
        request: The extended pipeline request.

    Returns:
        ScrapeResult dict from OCR on success, or None if:
        - No screenshot path provided
        - OCR extraction failed
        - Any error occurred (logged, never raised)
    """
    if not request.linkedin_screenshot_path:
        return None

    logger.info(
        "LinkedIn screenshot path provided: %s — running OCR",
        request.linkedin_screenshot_path,
    )

    try:
        result = process_linkedin_ocr(request.linkedin_screenshot_path)

        if result and result.get("success"):
            logger.info("OCR pipeline injection ready: %d chars extracted",
                        result.get("metadata", {}).get("char_count", 0))
        else:
            logger.warning("OCR pipeline injection: no usable result")

        return result

    except Exception as e:
        logger.error("OCR pipeline injection failed (non-fatal): %s", e)
        return None
