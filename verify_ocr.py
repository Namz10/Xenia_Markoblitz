
import asyncio
import logging
from analysis.ocr_identity import parse_ocr_profile
from analysis.experience_extractor import extract_experiences
from pipeline.persona_synthesizer import PersonaSynthesizer
from pipeline.schemas import CleanedProfile, LinguisticSignature

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_ocr_identity():
    print("\n--- Testing OCR Identity Extraction ---")
    headline_text = "Mahesh Bairagi\nSenior Specialist Software Architect at NICE Ltd\nPune, Maharashtra, India"
    profile = parse_ocr_profile(headline_text)
    print(f"Input: {headline_text}")
    print(f"Extracted: {profile}")
    assert profile["name"] == "Mahesh Bairagi"
    assert "Architect" in profile["role"]
    assert "NICE" in profile["company"]

def test_experience_extraction():
    print("\n--- Testing Experience Extraction ---")
    exp_text = """
    Senior Specialist Software Architect
    NICE Ltd
    Jan 2020 - Present
    Leading AI architecture and backend systems.
    
    Software Engineer
    Google
    2015 - 2019
    Worked on search infrastructure.
    """
    exps = extract_experiences(exp_text)
    print(f"Extracted {len(exps)} experiences")
    for i, exp in enumerate(exps):
        print(f"Exp {i+1}: {exp}")
    
    assert len(exps) >= 1
    assert "Architect" in exps[0]["role"]
    assert "NICE" in exps[0]["company"]

def test_persona_synthesis_integration():
    print("\n--- Testing Persona Synthesis Integration ---")
    
    # Mock CleanedProfile with OCR data injected
    profile = CleanedProfile(
        name="Mahesh Bairagi",
        role="", # Missing in main profile, should infer from fallback
        company="",
        raw_platform_data={
            "linkedin_manual": {
                "ocr_identity": {
                    "role": "Senior Specialist Software Architect",
                    "company": "NICE Ltd"
                },
                "ocr_experiences": [
                    {
                        "role": "Senior Specialist Software Architect",
                        "company": "NICE Ltd",
                        "description": "Leading AI architecture and backend systems using LLMs and Python."
                    }
                ]
            }
        }
    )
    
    signature = LinguisticSignature() # Default
    
    synthesizer = PersonaSynthesizer()
    persona = synthesizer.synthesize(profile, signature)
    
    print(f"Generated Persona:\nName: {persona.name}\nRole: {persona.role}\nCompany: {persona.company}")
    print(f"Seniority: {persona.seniority}")
    print(f"Industry: {persona.industry}")
    print(f"Experience Count: {len(persona.experience_summary)}")
    print("Outreach Hooks:")
    for hook in persona.outreach_hooks:
        print(f"- {hook}")
        
    # Assertions
    assert persona.role == "Senior Specialist Software Architect"
    assert persona.company == "NICE Ltd"
    assert persona.seniority == "Senior"
    assert persona.industry == "AI / Data"
    assert len(persona.experience_summary) > 0
    assert "LLM" in [k.lower() for k in persona.professional_interests] or \
           any("llm" in k.lower() for k in persona.professional_interests)

if __name__ == "__main__":
    test_ocr_identity()
    test_experience_extraction()
    test_persona_synthesis_integration()
    print("\nAll tests passed!")
