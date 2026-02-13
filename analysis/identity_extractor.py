"""
Identity Extraction — Extract role and company from LinkedIn text using heuristics.

This module provides fallback extraction when structured profile data is unavailable.
Uses pattern matching on common LinkedIn headline formats.
"""

import re
import logging
from typing import Tuple, Optional

logger = logging.getLogger(__name__)


def extract_identity(linkedin_text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extract role and company from LinkedIn headline/about text.
    
    Supports common patterns:
    - "Role at Company"
    - "Role of Company"
    - "Role @ Company"
    - Standalone role keywords
    
    Args:
        linkedin_text: Raw LinkedIn text (headline, about, etc.)
    
    Returns:
        Tuple of (role, company) or (None, None) if extraction fails
    
    Examples:
        >>> extract_identity("Founder at DeepLearning.AI")
        ('Founder', 'DeepLearning.AI')
        
        >>> extract_identity("CEO of OpenAI | AI Research")
        ('CEO', 'OpenAI')
        
        >>> extract_identity("Machine Learning Engineer @ Google")
        ('Machine Learning Engineer', 'Google')
    """
    if not linkedin_text:
        return None, None

    text = linkedin_text.strip()
    lines = text.split('\n')
    first_line = lines[0].strip() if lines else ""

    # Pattern 1: "Role at Company"
    if ' at ' in first_line:
        parts = first_line.split(' at ', 1)
        role = parts[0].strip()
        company = parts[1].split('|')[0].strip()  # Remove trailing metadata
        cleaned_role = clean_role(role)
        cleaned_company = clean_company(company)
        if cleaned_role and cleaned_company:
            logger.debug("Extracted identity: %s at %s", cleaned_role, cleaned_company)
            return cleaned_role, cleaned_company

    # Pattern 2: "Role of Company"
    if ' of ' in first_line:
        parts = first_line.split(' of ', 1)
        role = parts[0].strip()
        company = parts[1].split('|')[0].strip()
        cleaned_role = clean_role(role)
        cleaned_company = clean_company(company)
        if cleaned_role and cleaned_company:
            logger.debug("Extracted identity: %s of %s", cleaned_role, cleaned_company)
            return cleaned_role, cleaned_company

    # Pattern 3: "Role @ Company"
    if '@' in first_line:
        parts = first_line.replace('@', ' @ ').split(' @ ', 1)
        if len(parts) == 2:
            role = parts[0].strip()
            company = parts[1].split('|')[0].strip()
            cleaned_role = clean_role(role)
            cleaned_company = clean_company(company)
            if cleaned_role and cleaned_company:
                logger.debug("Extracted identity: %s @ %s", cleaned_role, cleaned_company)
                return cleaned_role, cleaned_company

    # Pattern 4: role keywords only (no company)
    role_keywords = {
        'founder': 'Founder',
        'co-founder': 'Co-Founder',
        'ceo': 'CEO',
        'cto': 'CTO',
        'cfo': 'CFO',
        'vp': 'VP',
        'engineer': 'Engineer',
        'developer': 'Developer',
        'designer': 'Designer',
        'manager': 'Manager',
        'director': 'Director',
        'lead': 'Lead',
        'head': 'Head',
        'professor': 'Professor',
        'researcher': 'Researcher',
        'scientist': 'Scientist',
        'analyst': 'Analyst',
        'consultant': 'Consultant',
    }

    lower = first_line.lower()
    for keyword, standardized in role_keywords.items():
        if keyword in lower:
            logger.debug("Extracted role keyword: %s", standardized)
            return standardized, None

    logger.debug("No identity extracted from LinkedIn text")
    return None, None


def clean_role(role_text: str) -> Optional[str]:
    """
    Clean and normalize role text.
    
    Removes special characters and excess whitespace while preserving hyphens and slashes.
    
    Args:
        role_text: Raw role string
    
    Returns:
        Cleaned role or None if invalid
    """
    if not role_text:
        return None
    
    # Remove excess punctuation but keep hyphens and slashes
    role_text = re.sub(r'[^\w\s\-\/]', '', role_text)
    role_text = role_text.strip()
    
    # Remove if too short (likely noise)
    if len(role_text) < 2:
        return None
    
    return role_text


def clean_company(company_text: str) -> Optional[str]:
    """
    Clean and normalize company name.
    
    Removes legal entity suffixes and special characters.
    
    Args:
        company_text: Raw company string
    
    Returns:
        Cleaned company name or None if invalid
    """
    if not company_text:
        return None
    
    # Remove special chars but keep dots, hyphens, and ampersands
    company_text = re.sub(r'[^\w\s\.\-&]', '', company_text)
    
    # Remove common legal suffixes
    company_text = re.sub(r'\s+(Inc|LLC|Ltd|Corp|Corporation|Co)\.?$', '', company_text, flags=re.IGNORECASE)
    
    company_text = company_text.strip()
    
    # Remove if too short (likely noise)
    if len(company_text) < 2:
        return None
    
    return company_text
