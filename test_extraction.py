from analysis.experience_extractor import extract_experiences
import json

test_text = """
Founding AI Engineer
SimpleTherapy - Full-time
Oct 2025 - Nov 2025
first founding ai engineer

Founder
metronis - Self-employed
Jul 2024 - Present
AI safety and LLM evals
"""

exps = extract_experiences(test_text)
print(json.dumps(exps, indent=2))
