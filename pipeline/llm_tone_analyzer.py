"""
LLM-Based Tone & Style Analyzer.
Uses local LLM to analyze communication style, formality, and linguistic nuances.
Provides high-fidelity results compared to regex/heuristic analysis.
"""

import json
import logging
import re
from typing import Dict, List, Optional
from services.llm_service import get_llm_service

logger = logging.getLogger("llm_tone_analyzer")

def analyze_tone_with_llm(text_samples: List[str]) -> Dict:
    """
    Analyze communication style using local LLM.
    
    Args:
        text_samples: List of text samples (bios, posts, etc.)
        
    Returns:
        Dict containing formality_score, slang_style, emoji_style, hinglish_detected, etc.
    """
    combined_text = "\n---\n".join(text_samples).strip()
    if not combined_text or len(combined_text) < 20:
        logger.warning("Insufficient text for LLM tone analysis")
        return _default_tone_profile()

    llm = get_llm_service()
    
    prompt = f"""Analyze communication style from these text samples. Return ONLY JSON.

TEXT samples:
{combined_text[:3000]}

Analyze:
1. Formality (0-100):
   - 0-30: Very casual (uses BROOO, crackeddd, lwk, all lowercase, slang)
   - 31-60: Mixed/Conversational
   - 61-100: Formal (proper grammar, professional vocabulary)

2. Slang usage: heavy / moderate / minimal
   Indicators: BROOO, crackeddd, lwk, fr, ngl, deadass, bet, cap

3. Emoji usage: heavy / moderate / minimal

4. Hinglish detection: true / false
   Indicators: yaar, bhai, kaafi, matlab, aur, lekin

JSON FORMAT:
{{
  "formality_score": 15,
  "slang_style": "heavy",
  "emoji_style": "moderate",
  "hinglish_detected": false,
  "tone_description": "Extremely casual, high energy, technical but informal",
  "channel_recommendations": {{
    "whatsapp": "Match their casual energy, use slang naturally",
    "email": "Keep it semi-professional but approachable"
  }}
}}

CRITICAL: Return ONLY valid JSON. No markdown, no chatting.
JSON:"""

    try:
        response = llm.generate(
            prompt=prompt,
            temperature=0.1,
            max_tokens=1000,
            system_prompt="You are a linguistic analysis assistant. Return ONLY valid JSON."
        )
        
        parsed = _extract_json(response)
        validated = _validate_tone_profile(parsed)
        
        logger.info(f"✅ LLM Tone Analysis Complete: Formality={validated['formality_score']}")
        return validated
        
    except Exception as e:
        logger.error(f"LLM Tone Analysis failed: {e}")
        return _default_tone_profile()

def _extract_json(response: str) -> Dict:
    """Extract JSON from LLM response strings."""
    response = response.strip()
    # Try to find JSON in markdown
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
    if json_match:
        response = json_match.group(1)
    else:
        # Try to find first curly brace to last curly brace
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)
            
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return {}

def _validate_tone_profile(data: Dict) -> Dict:
    """Validate and normalize tone profile data."""
    profile = _default_tone_profile()
    
    # Formality score (0-100)
    try:
        score = int(data.get("formality_score", 50))
        profile["formality_score"] = max(0, min(100, score))
    except (ValueError, TypeError):
        pass

    # Style enums
    valid_styles = ["heavy", "moderate", "minimal"]
    
    slang = str(data.get("slang_style", "")).lower()
    if slang in valid_styles:
        profile["slang_style"] = slang
        
    emoji = str(data.get("emoji_style", "")).lower()
    if emoji in valid_styles:
        profile["emoji_style"] = emoji
        
    # Hinglish (bool)
    profile["hinglish_detected"] = bool(data.get("hinglish_detected", False))
    
    # Textual descriptions
    profile["tone_description"] = str(data.get("tone_description", "")).strip()
    
    # Recommendations (dict)
    recs = data.get("channel_recommendations")
    if isinstance(recs, dict):
        profile["channel_recommendations"] = {str(k): str(v) for k, v in recs.items()}
        
    return profile

def _default_tone_profile() -> Dict:
    """Default values for tone profile."""
    return {
        "formality_score": 50,
        "slang_style": "moderate",
        "emoji_style": "moderate",
        "hinglish_detected": False,
        "tone_description": "",
        "channel_recommendations": {}
    }
