"""
OCR Upload Endpoint — standalone FastAPI router for LinkedIn screenshot uploads.

This file adds a /upload-screenshot endpoint WITHOUT modifying app.py.
To activate, import and include this router in your FastAPI app:

    from analysis.ocr_upload_router import router as ocr_router
    app.include_router(ocr_router)
"""

import logging
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from analysis.linkedin_ocr_adapter import process_linkedin_ocr

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ocr"])

# Directory to store uploaded screenshots temporarily
UPLOAD_DIR = Path(__file__).parent.parent / "uploads" / "screenshots"


@router.post("/upload-screenshot")
async def upload_linkedin_screenshot(file: UploadFile = File(...)):
    """
    Upload a LinkedIn profile screenshot for OCR extraction.

    Saves the file, runs OCR, and returns the extracted ScrapeResult dict
    that can be merged into the pipeline's scrape_results.

    Returns:
        - ocr_result: ScrapeResult-compatible dict (or null if OCR failed)
        - extracted_text: raw extracted text
        - success: whether OCR produced usable text
    """
    # Validate file type
    allowed_types = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp", "image/tiff"}
    if file.content_type and file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Supported: {', '.join(allowed_types)}"
        )

    # Save uploaded file
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_ext = os.path.splitext(file.filename or "screenshot.png")[1] or ".png"
    save_name = f"linkedin_{uuid.uuid4().hex[:12]}{file_ext}"
    save_path = UPLOAD_DIR / save_name

    try:
        contents = await file.read()
        with open(save_path, "wb") as f:
            f.write(contents)
        logger.info("Screenshot saved: %s (%d bytes)", save_path, len(contents))
    except Exception as e:
        logger.error("Failed to save uploaded screenshot: %s", e)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file")

    # Run OCR
    try:
        ocr_result = process_linkedin_ocr(str(save_path))

        if ocr_result and ocr_result.get("success"):
            return {
                "success": True,
                "extracted_text": ocr_result.get("raw_text", ""),
                "ocr_result": ocr_result,
                "image_path": str(save_path),
            }
        else:
            return {
                "success": False,
                "extracted_text": "",
                "ocr_result": None,
                "image_path": str(save_path),
                "message": "OCR could not extract usable text from the screenshot",
            }
    except Exception as e:
        logger.error("OCR processing failed (non-fatal): %s", e)
        return {
            "success": False,
            "extracted_text": "",
            "ocr_result": None,
            "error": str(e),
        }
