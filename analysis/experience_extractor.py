"""
Experience Extraction Module.

Extracts structured work history (Role, Company, Description) from
raw OCR text of LinkedIn "Experience" sections.
"""

import re
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def extract_experiences(text: str) -> List[Dict[str, str]]:
    """
    Extract structured work history from noisy OCR text using block-based heuristics.
    """
    if not text:
        return []

    lines = [l.strip() for l in text.split("\n") if l.strip()]
    experiences = []

    noise_keywords = {"mos", "Present", "India", "United", "connections", "followers"}

    i = 0
    while i < len(lines) - 1:
        role_line = lines[i]
        next_line = lines[i + 1]

        # Heuristic: role-like line
        # 1) Capitalized words 
        # 2) Length < 60 chars 
        # 3) No noise keywords
        # 4) Followed by a line with a dash (standard LinkedIn metadata/company line)
        
        is_role_candidate = (
            len(role_line) < 60 
            and any(c.isupper() for c in role_line)
            and not any(k in role_line for k in noise_keywords)
        )

        if is_role_candidate and " - " in next_line:
            role = role_line
            # Extract company from text before " - "
            company = next_line.split(" - ")[0].strip()

            description = ""
            # The line after metadata (i+2 usually dates/location) might be the description
            # Following the user's algorithm: i + 3
            if i + 3 < len(lines):
                description = lines[i + 3]

            experiences.append({
                "role": role,
                "company": company,
                "description": description
            })

            # Jump ahead past the block
            i += 4
        else:
            i += 1

    return experiences[:5]
