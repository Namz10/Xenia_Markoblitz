"""
LinkedIn Screenshot OCR Extractor — offline text extraction using Tesseract.

Converts a LinkedIn profile screenshot into raw text that can be fed
into the existing manual_linkedin processor.

Dependencies:
    - pytesseract (Python wrapper)
    - Pillow (image handling)
    - tesseract-ocr (system package: sudo apt install tesseract-ocr)
"""

import logging
import os
from typing import Optional

import pytesseract

logger = logging.getLogger(__name__)


def _preprocess_image(image_path: str):
    """
    Load and preprocess image for better OCR accuracy.

    Steps:
        1. Open image with PIL
        2. Convert to grayscale
        3. Enhance contrast
        4. Apply adaptive thresholding via binarisation

    Returns:
        PIL.Image ready for OCR, or None on failure.
    """
    try:
        from PIL import Image, ImageEnhance, ImageFilter

        img = Image.open(image_path)

        # Convert to grayscale
        img = img.convert("L")

        # Enhance contrast (LinkedIn screenshots often have low contrast text)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)

        # Sharpen for crisper character edges
        img = img.filter(ImageFilter.SHARPEN)

        # Resize if too small (Tesseract works better with larger images)
        width, height = img.size
        if width < 1000:
            scale = 1000 / width
            img = img.resize(
                (int(width * scale), int(height * scale)),
                Image.LANCZOS,
            )

        logger.debug(
            "Image preprocessed: %dx%d → %dx%d",
            width, height, img.size[0], img.size[1],
        )
        return img

    except Exception as e:
        logger.error("Image preprocessing failed for '%s': %s", image_path, e)
        return None


def _clean_ocr_output(raw_text: str) -> str:
    """
    Clean raw Tesseract output to remove OCR noise AND LinkedIn UI artifacts.

    - Strip OCR garbage (pipes, underscores, single-char lines)
    - Remove LinkedIn navigation/UI elements
    - Remove engagement metrics, ads, sidebar content
    - Keep only useful profile data (name, headline, about, experience, etc.)
    """
    import re

    if not raw_text:
        return ""

    text = raw_text.strip()

    # ── OCR artifact removal ──────────────────────────────────────────────
    text = re.sub(r"[|]{2,}", "", text)
    text = re.sub(r"[_]{3,}", "", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # ── LinkedIn UI noise removal ─────────────────────────────────────────

    # Navigation bar / header items
    linkedin_nav = [
        r"Home", r"My Network", r"Jobs", r"Messaging", r"Notifications",
        r"Post.*Impression", r"Search", r"Premium", r"Try Premium",
        r"LinkedIn", r"Work", r"Advertise", r"Learning",
    ]

    # Sidebar / engagement / UI elements
    linkedin_ui = [
        r"People also viewed",
        r"People you may know",
        r"More profiles for you",
        r"Show (more|all|fewer|less)",
        r"See (more|all|fewer|less)",
        r"View.*full.*profile",
        r"\d+ connections?",
        r"\d+ followers?",
        r"\d+ following",
        r"\d+ mutual connections?",
        r"\d+ posts?",
        r"\d+ (like|comment|share|repost)s?",
        r"Likes? & comments?",
        r"Connect",
        r"^Follow$",
        r"^Message$",
        r"^More$",
        r"^Save$",
        r"Send.*InMail",
        r"Open to work",
        r"Hiring",
        r"Add profile section",
        r"Enhance profile",
        r"Open to",
        r"Add a photo",
        r"Edit.*intro",
        r"Contact info",
        r"promoted",
        r"Sponsored",
        r"Ad$",
        r"Report.*post",
        r"Copy link",
        r"Embed this post",
        r"© \d{4}",
        r"Terms.*Conditions",
        r"Privacy Policy",
        r"Cookie Policy",
        r"Help Center",
        r"Accessibility",
        r"User Agreement",
    ]

    # Remove matching lines
    all_noise = linkedin_nav + linkedin_ui
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # Skip empty or single-char lines
        if len(stripped) <= 1:
            continue
        # Skip lines matching LinkedIn UI patterns
        is_noise = False
        for pattern in all_noise:
            if re.search(pattern, stripped, re.IGNORECASE):
                is_noise = True
                break
        if not is_noise:
            cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)

    # Remove inline noise
    text = re.sub(r"(Connect|Message|Follow|View profile)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+ connections?\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+ followers?\b", "", text, flags=re.IGNORECASE)

    # Remove URLs (often OCR'd from link previews)
    text = re.sub(r"http[s]?://\S+", "", text)

    # Remove email addresses (privacy)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "", text)

    # Final whitespace cleanup
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_text_from_linkedin_screenshot(image_path: str) -> str:
    """
    Extract text from a LinkedIn profile screenshot using Tesseract OCR.

    This function is designed to NEVER raise fatal errors. On any failure
    it returns an empty string and logs the error.

    Args:
        image_path: Absolute or relative path to the screenshot image file.

    Returns:
        Extracted and cleaned text string, or "" on failure.
    """
    # ── Validate input ────────────────────────────────────────────────────
    if not image_path:
        logger.warning("OCR called with empty image path")
        return ""

    if not os.path.isfile(image_path):
        logger.warning("OCR image file not found: %s", image_path)
        return ""

    # ── Preprocess ────────────────────────────────────────────────────────
    logger.info("Starting OCR extraction from: %s", image_path)
    processed_img = _preprocess_image(image_path)
    if processed_img is None:
        logger.error("OCR preprocessing failed, returning empty text")
        return ""

    # ── Run Tesseract ─────────────────────────────────────────────────────
    try:

        raw_text = pytesseract.image_to_string(
            processed_img,
            lang="eng",
            config="--psm 4 --oem 3",  # PSM 4: assume a single column of text of variable sizes
        )

        cleaned = _clean_ocr_output(raw_text)

        # Return both for different downstream consumers
        result = {
            "raw": raw_text,
            "cleaned": cleaned
        }

        logger.info("[OCR RAW TEXT]")
        logger.info(raw_text)
        logger.info("[OCR CLEAN TEXT]")
        logger.info(cleaned)

        if cleaned:
            logger.info(
                "OCR extraction successful: %d chars (raw: %d chars)",
                len(cleaned), len(raw_text),
            )
        else:
            logger.warning("OCR produced no usable text from: %s", image_path)

        return result

    except Exception as e:
        logger.error("Tesseract OCR failed for '%s': %s", image_path, e)
        return ""
