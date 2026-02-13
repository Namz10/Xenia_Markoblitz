"""
Tests for LinkedIn Screenshot OCR feature.

Covers:
    - ocr_linkedin.py (extraction + preprocessing + cleaning)
    - linkedin_ocr_adapter.py (adapter produces correct dict shape)
    - Integration with existing build_corpus
"""

from __future__ import annotations

import os
import pytest
from unittest.mock import patch, MagicMock


# ═══════════════════════════════════════════════════════════════════════════════
# OCR EXTRACTOR TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestOCRExtractor:
    """Tests for analysis.ocr_linkedin.extract_text_from_linkedin_screenshot."""

    def test_returns_empty_on_empty_path(self):
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot
        assert extract_text_from_linkedin_screenshot("") == ""

    def test_returns_empty_on_missing_file(self):
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot
        result = extract_text_from_linkedin_screenshot("/nonexistent/path/image.png")
        assert result == ""

    def test_returns_empty_on_none_path(self):
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot
        assert extract_text_from_linkedin_screenshot(None) == ""

    @patch("analysis.ocr_linkedin.pytesseract")
    @patch("analysis.ocr_linkedin._preprocess_image")
    def test_extracts_text_from_valid_image(self, mock_preprocess, mock_tess, tmp_path):
        """Happy path: Tesseract returns text, function cleans and returns it."""
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot

        # Create a dummy file so os.path.isfile passes
        dummy_file = tmp_path / "screenshot.png"
        dummy_file.write_bytes(b"fake image data")

        mock_preprocess.return_value = MagicMock()  # Fake PIL Image
        mock_tess.image_to_string.return_value = (
            "Senior ML Engineer at DeepSignal AI\n\n\n"
            "Building production ML systems.\n"
            "Previously at Google Brain.\n"
        )

        result = extract_text_from_linkedin_screenshot(str(dummy_file))

        assert "Senior ML Engineer" in result
        assert "DeepSignal AI" in result
        assert "Google Brain" in result
        assert len(result) > 0
        mock_tess.image_to_string.assert_called_once()

    @patch("analysis.ocr_linkedin.pytesseract")
    @patch("analysis.ocr_linkedin._preprocess_image")
    def test_returns_empty_on_tesseract_error(self, mock_preprocess, mock_tess, tmp_path):
        """Tesseract raises → function returns empty string, no exception."""
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot

        dummy_file = tmp_path / "bad.png"
        dummy_file.write_bytes(b"bad data")

        mock_preprocess.return_value = MagicMock()
        mock_tess.image_to_string.side_effect = RuntimeError("Tesseract crashed")

        result = extract_text_from_linkedin_screenshot(str(dummy_file))
        assert result == ""

    @patch("analysis.ocr_linkedin._preprocess_image")
    def test_returns_empty_on_preprocess_failure(self, mock_preprocess, tmp_path):
        """Preprocessing fails → empty string returned."""
        from analysis.ocr_linkedin import extract_text_from_linkedin_screenshot

        dummy_file = tmp_path / "corrupt.png"
        dummy_file.write_bytes(b"corrupt")

        mock_preprocess.return_value = None

        result = extract_text_from_linkedin_screenshot(str(dummy_file))
        assert result == ""


# ═══════════════════════════════════════════════════════════════════════════════
# OCR TEXT CLEANING TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestOCRCleaning:
    """Tests for the _clean_ocr_output helper."""

    def test_collapses_whitespace(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        result = _clean_ocr_output("hello    world")
        assert result == "hello world"

    def test_collapses_newlines(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        result = _clean_ocr_output("hello\n\n\n\n\nworld")
        # Blank lines between are single-char or empty, so they get filtered
        # The key assertion: no more than 2 consecutive newlines in output
        assert "\n\n\n" not in result
        assert "hello" in result
        assert "world" in result

    def test_removes_pipe_artifacts(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        result = _clean_ocr_output("hello ||| world")
        assert "|||" not in result

    def test_removes_underscore_lines(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        result = _clean_ocr_output("hello\n_____\nworld")
        assert "_____" not in result

    def test_empty_input(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        assert _clean_ocr_output("") == ""
        assert _clean_ocr_output(None) == ""

    def test_filters_single_char_noise_lines(self):
        from analysis.ocr_linkedin import _clean_ocr_output
        result = _clean_ocr_output("Hello World\n.\n|\nValid Line")
        assert "Valid Line" in result
        # Single-char lines removed
        lines = result.split("\n")
        for line in lines:
            if line.strip():
                assert len(line.strip()) > 1


# ═══════════════════════════════════════════════════════════════════════════════
# ADAPTER TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestLinkedInOCRAdapter:
    """Tests for analysis.linkedin_ocr_adapter.process_linkedin_ocr."""

    @patch("analysis.linkedin_ocr_adapter.extract_text_from_linkedin_screenshot")
    def test_returns_none_on_empty_ocr(self, mock_ocr):
        """If OCR returns nothing, adapter returns None."""
        from analysis.linkedin_ocr_adapter import process_linkedin_ocr

        mock_ocr.return_value = ""
        result = process_linkedin_ocr("/some/image.png")
        assert result is None

    @patch("analysis.linkedin_ocr_adapter.extract_text_from_linkedin_screenshot")
    def test_returns_scrape_result_dict(self, mock_ocr):
        """Valid OCR text → correct ScrapeResult dict structure."""
        from analysis.linkedin_ocr_adapter import process_linkedin_ocr

        mock_ocr.return_value = "Senior Engineer at TechCorp. Building ML pipelines."

        result = process_linkedin_ocr("/some/image.png")

        assert result is not None
        assert result["platform"] == "linkedin_ocr"
        assert result["success"] is True
        assert "raw_text" in result
        assert "Senior Engineer" in result["raw_text"] or "TechCorp" in result["raw_text"]
        assert result["metadata"]["source"] == "ocr_screenshot"
        assert result["metadata"]["image_path"] == "/some/image.png"
        assert result["metadata"]["manual"] is True  # Inherited from manual_linkedin

    @patch("analysis.linkedin_ocr_adapter.extract_text_from_linkedin_screenshot")
    def test_result_has_required_fields(self, mock_ocr):
        """Result must have all fields expected by build_corpus."""
        from analysis.linkedin_ocr_adapter import process_linkedin_ocr

        mock_ocr.return_value = "Data Scientist at BigCo"

        result = process_linkedin_ocr("/path/to/img.png")

        required_keys = {"platform", "data", "raw_text", "success", "error", "metadata"}
        assert required_keys.issubset(set(result.keys()))


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION — OCR result compatible with build_corpus
# ═══════════════════════════════════════════════════════════════════════════════

class TestOCRCorpusIntegration:
    """Verify that OCR adapter output plugs into the existing corpus builder."""

    @patch("analysis.linkedin_ocr_adapter.extract_text_from_linkedin_screenshot")
    def test_ocr_result_accepted_by_build_corpus(self, mock_ocr):
        """build_corpus should accept OCR results alongside normal scrape results."""
        from analysis.linkedin_ocr_adapter import process_linkedin_ocr
        from analysis.deduplication import build_corpus

        mock_ocr.return_value = "VP of Engineering at CloudScale. 15 years experience."

        ocr_result = process_linkedin_ocr("/some/screenshot.png")
        assert ocr_result is not None

        # Combine with a normal scrape result
        normal_result = {
            "platform": "github",
            "success": True,
            "data": {"profile": {"name": "Test User", "bio": "Developer"}},
            "raw_text": "Test user bio from GitHub.",
            "metadata": {},
        }

        # This should not raise
        corpus = build_corpus([normal_result, ocr_result])

        assert corpus.total_entries > 0
        assert corpus.total_chars > 0
