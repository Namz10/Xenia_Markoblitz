"""
OCR Identity Extraction Module.

Provides robust cleaning and heuristic extraction for raw OCR text
(e.g., from LinkedIn screenshots) to serve as a fallback when
digital scraping fails.
"""

import re
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


def clean_ocr_text(text: str) -> str:
    """
    Lightly clean raw OCR text for identity extraction.
    
    Only removes:
    - Navigation words (Home, Message, Connect)
    - URLs
    - Email addresses
    
    Preserves:
    - Handles like @mit
    - Capitalized words (crucial for names)
    - Short tokens (often part of titles)
    """
    if not text:
        return ""

    # 1. Remove Navigation noise
    nav_noise = r"\b(Home|Message|Connect|My Network|Jobs|Notifications|Work|Search|Profile|Activity|Experience|About|More)\b"
    cleaned = re.sub(nav_noise, " ", text, flags=re.IGNORECASE)

    # 2. Remove URLs
    cleaned = re.sub(r"http[s]?://\S+", " ", cleaned)

    # 3. Remove Email addresses
    cleaned = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", " ", cleaned)

    # 4. Normalize whitespace only (don't remove specific chars like | or © if they follow words)
    # But do remove them if they stand alone as blobs
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned


def extract_basic_profile(text: str) -> Dict[str, str]:
    """
    Heuristically extract identity fields from cleaned OCR text.
    
    Returns:
        Dict with keys: name, role, company
    """
    profile = {
        "name": "",
        "role": "",
        "company": ""
    }
    
    if not text:
        return profile

    # ── Strategy 1: Name Extraction ──────────────────────────────────────
    # Heuristic: First 2-3 capitalized words are often the name.
    # Exclude common header words like "Profile", "Activity", "Experience"
    
    # Split by words
    words = text.split()
    
    # Filter out known non-name headers (common in LinkedIn screenshots)
    skip_starts = {"profile", "activity", "experience", "about", "connect", "message", "more"}
    
    potential_name = []
    for w in words[:5]: # Check first 5 words
        # Clean punctuation
        w_clean = re.sub(r"[^\w]", "", w)
        if not w_clean:
            continue
            
        # Stop if we hit a known header keyword or lowercase word
        if w_clean.lower() in skip_starts:
            break
            
        if w[0].isupper():
            potential_name.append(w)
        else:
            # If we hit a lowercase word, name is likely done
            break
    
    if potential_name:
        profile["name"] = " ".join(potential_name)

    # ── Strategy 2: Role Extraction ──────────────────────────────────────
    # Look for known role keywords and capture the surrounding phrase.
    
    role_keywords = [
        "Architect", "Engineer", "Developer", "Manager", "Specialist", 
        "Lead", "Director", "Consultant", "Founder", "Co-Founder", 
        "Officer", "President", "VP", "Head", "Scientist"
    ]
    
    seniority_prefixes = [
        "Senior", "Principal", "Lead", "Chief", "Staff", "Junior", "Associate"
    ]
    
    # Regex to capture: (Seniority)? (Role Keyword) ...
    # precise but flexible method
    
    # Construct a regex pattern for roles
    # \b((?:Senior|Principal...)\s+)?\w*\s*(?:Architect|Engineer...)\b
    
    seniority_pattern = "(?:" + "|".join(seniority_prefixes) + ")"
    role_keyword_pattern = "(?:" + "|".join(role_keywords) + ")"
    
    # Try to find a role phrase
    # Matches: "Senior Software Architect", "Lead Developer", "Product Manager"
    # We look for up to 3 words before the keyword to capture "Software", "Product", etc.
    
    role_regex = re.compile(
        rf"\b({seniority_pattern}\s+)?(\w+\s+)?{role_keyword_pattern}", 
        re.IGNORECASE
    )
    
    role_match = role_regex.search(text)
    if role_match:
        # Extract the full match, but be careful not to grab too much
        # We might need to expand slightly to get "Software" in "Software Engineer"
        
        # Simpler approach: find the match, then grab a few words around it
        start, end = role_match.span()
        
        # Look backwards for 1-2 qualifier words (e.g. "Software", "Full Stack")
        # that are NOT the name
        
        # For now, trust the regex which captures (Prefix)? (Word)? (Role)
        # e.g. "Senior Specialist Software Architect" 
        # The regex above is slightly limited. Let's try a broader scan.
        
        # Broad scan: Find the keyword, take 3 words before and 2 after?
        # Better: Use the pattern we defined which captures [Seniority] [Word] [Keyword]
        
        # Let's improve the regex to capture multiple words before the role keyword
        # "Senior Specialist Software Architect" -> Pre: "Senior Specialist Software", Key: "Architect"
        pass

    # Improved Role Regex: (Seniority words)? (Adjectives/Nouns)* (Role Keyword)
    # We'll allow up to 3 intervening words
    full_role_pattern = re.compile(
        rf"\b(?:{seniority_pattern}\s+)*(?:\w+\s+){{0,3}}{role_keyword_pattern}",
        re.IGNORECASE
    )
    
    matches = full_role_pattern.findall(text)
    if matches:
        # Sort by length (longest match is usually the most specific role)
        # "Software Architect" vs "Architect"
        matches.sort(key=len, reverse=True)
        # Take the best one, but ensure it's not just "Lead" (too generic)
        best_role = matches[0].strip()
        
        # Sanity check: don't pick if it overlaps exactly with the name
        if best_role.lower() != profile["name"].lower():
            profile["role"] = best_role

    # ── Strategy 3: Company Extraction ───────────────────────────────────
    # Look for "at <Company>"
    
    company_match = re.search(r"\bat\s+([A-Z][\w\s&]+)", text)
    if company_match:
        # Get the group
        raw_company = company_match.group(1).strip()
        
        # Stop at common delimiters or role keywords
        # e.g. "at NICE Ltd Senior Architect" -> we want "NICE Ltd"
        
        # Split by words
        comp_words = raw_company.split()
        final_comp = []
        
        for w in comp_words:
            # Stop if we hit a role keyword
            clean_w = re.sub(r"[^\w]", "", w)
            if any(k.lower() == clean_w.lower() for k in role_keywords):
                break
            if any(s.lower() == clean_w.lower() for s in seniority_prefixes):
                break
            # Stop if it looks like a location header? (TODO: refine)
            
            final_comp.append(w)
            
        if final_comp:
            profile["company"] = " ".join(final_comp)

    return profile


def parse_ocr_profile(text: str) -> Dict[str, str]:
    """
    Orchestrate cleaning and extraction.
    
    Args:
        text: Raw OCR text.
        
    Returns:
        Dict with keys: name, role, company.
    """
    if not text:
        return {"name": "", "role": "", "company": ""}
        
    cleaned = clean_ocr_text(text)
    logger.debug(f"Cleaned OCR Text: {cleaned[:100]}...")
    
    profile = extract_basic_profile(cleaned)
    logger.info(f"OCR Identity Extracted: {profile}")
    
    return profile
