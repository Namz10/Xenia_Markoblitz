"""
Enhanced OCR → Structured JSON Parser
Uses small fast LLM (priority: qwen2.5:1.5b) to parse OCR text into high-fidelity profiles.
"""

import json
import re
import logging
from typing import Dict

logger = logging.getLogger("ocr_parser")


def parse_ocr_to_structured_json(ocr_text: str, llm_service) -> dict:
    """
    Parse OCR text into structured profile using local LLM.
    
    Args:
        ocr_text: Raw OCR text from LinkedIn screenshot(s)
        llm_service: Singleton OllamaService instance
        
    Returns:
        Structured profile dict
    """
    
    if not ocr_text or len(ocr_text.strip()) < 50:
        logger.warning("OCR text too short or empty")
        return _empty_profile()
    
    # Build extraction prompt
    prompt = _build_extraction_prompt(ocr_text)
    
    try:
        # Call Ollama via service
        # Temperature 0.0 for deterministic extraction
        response = llm_service.generate(
            prompt=prompt,
            temperature=0.0,
            max_tokens=2000,
            system_prompt="You are a precise data extraction agent. Return ONLY valid JSON."
        )
        
        # Extract JSON from potential markdown/conversational wrapper
        parsed = _extract_json(response)
        
        # Validate and normalize
        validated = _validate(parsed)
        
        logger.info(f"✅ OCR Parsed Profile: {validated.get('name') or 'Unknown'}")
        return validated
        
    except Exception as e:
        logger.error(f"OCR Parse failed: {e}")
        return _empty_profile()


def _build_extraction_prompt(ocr_text: str) -> str:
    """Build extraction prompt based on user proven strategy"""
    
    return f"""Extract LinkedIn profile data from this text. Return ONLY valid JSON.

TEXT:
{ocr_text}

EXTRACTION RULES:
1. Name: Extract REAL NAME (e.g., "Arnav Sonavane"), NOT username (e.g., "w2sgarnav"). 
   - If only a username is found, leave "name" empty.
2. Role: Extract current job title (e.g., "Research Intern").
3. Company: Extract current company/institution (e.g., "Massachusetts Institute of Technology").
4. Skills: Extract ALL technical skills mentioned (programming languages, frameworks, domains).
5. Interests: Extract specific professional interests (not generic terms like "AI").
6. About: Extract bio/summary if present.
7. Experiences: Extract ALL past roles with descriptions.

SKILL EXTRACTION:
- Look for: "ML", "NLP", "Python", "TypeScript", etc.
- Look for: "@stanfordnlp", "@MIT", "@Harvard" → these indicate affiliations/expertise.
- Look for: "audio evals", "emotion detection", "computational biology" → these are domain skills.
- Check: bio, experience descriptions, project descriptions.

INTEREST EXTRACTION:
- Be SPECIFIC: prefer "emotion detection" over "AI research".
- Example: "worked on audio evals and emotion detection" → interests: ["audio evaluation", "emotion detection"].

REQUIRED JSON FORMAT:
{{
  "name": "First Last (REAL NAME, not username)",
  "current_role": "Current Job Title",
  "current_company": "Current Company/Institution",
  "location": "City, Country",
  "about": "Bio/summary text if present",
  "skills": ["skill1", "skill2", "skill3"],
  "professional_interests": ["interest1", "interest2"],
  "experiences": [
    {{
      "role": "Job Title",
      "company": "Company Name",
      "duration": "Time period",
      "description": "What they did/built"
    }}
  ]
}}

CRITICAL: Return ONLY the JSON object. No markdown, no explanation.

JSON OUTPUT:"""


def _extract_json(llm_response: str) -> dict:
    """Extract JSON from LLM response"""
    response = llm_response.strip()
    
    # Try to find JSON block in markdown
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
    if json_match:
        response = json_match.group(1)
    
    # Try to find any curly brace structure
    else:
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)
    
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        logger.error("Failed to decode JSON from LLM response")
        return {}


def _validate(data: dict) -> dict:
    """Validates and cleans data to match expected pipeline schema"""
    profile = {
        "name": _clean_name(str(data.get("name", "")).strip()),
        "current_role": str(data.get("current_role", "")).strip(),
        "current_company": str(data.get("current_company", "")).strip(),
        "location": str(data.get("location", "")).strip(),
        "about": str(data.get("about", "")).strip(),
        "skills": [],
        "professional_interests": [],
        "experiences": []
    }
    
    # Sanitize name - if it's clearly a username, empty it
    if not _is_real_name(profile["name"]):
        profile["name"] = ""

    # Validate lists
    if isinstance(data.get("skills"), list):
        profile["skills"] = [str(s).strip() for s in data["skills"] if s][:15]
    
    if isinstance(data.get("professional_interests"), list):
        profile["professional_interests"] = [str(i).strip() for i in data["professional_interests"] if i][:10]
        
    if isinstance(data.get("experiences"), list):
        for exp in data["experiences"]:
            if isinstance(exp, dict) and (exp.get("role") or exp.get("company")):
                profile["experiences"].append({
                    "role": str(exp.get("role", "")).strip(),
                    "company": str(exp.get("company", "")).strip(),
                    "duration": str(exp.get("duration", "")).strip(),
                    "description": str(exp.get("description", "")).strip()
                })
                
    return profile


def _is_real_name(name: str) -> bool:
    """Heuristic to check if a string is a real name vs username"""
    if not name: return False
    # Usernames are often lowercase, have numbers, or no spaces
    if name.islower(): return False
    if any(c.isdigit() for c in name): return False
    if ' ' not in name: return False
    return True


def _clean_name(name: str) -> str:
    """Remove common artifacts from extracted name"""
    if not name: return ""
    # Remove "@" prefix if LLM grabbed handle
    name = re.sub(r'^@', '', name)
    return name


def _empty_profile() -> dict:
    """Default empty structure"""
    return {
        "name": "",
        "current_role": "",
        "current_company": "",
        "location": "",
        "about": "",
        "skills": [],
        "professional_interests": [],
        "experiences": []
    }


def replace_linkedin_scraper(ocr_text: str, llm_service) -> dict:
    """
    Drop-in replacement for LinkedIn scraper.
    Converts OCR structured data to legacy scraper format for V2 pipeline ingestion.
    """
    structured = parse_ocr_to_structured_json(ocr_text, llm_service)
    
    return {
        "name": structured["name"],
        "role": structured["current_role"],
        "company": structured["current_company"],
        "location": structured["location"],
        "about": structured["about"],
        "experience_summary": structured["experiences"],
        "skills": structured["skills"],
        "professional_interests": structured["professional_interests"],
        "success": True if structured["name"] or structured["current_role"] else False
    }
