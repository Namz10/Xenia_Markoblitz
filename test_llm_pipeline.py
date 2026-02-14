
import asyncio
import logging
from pipeline.schemas import CleanedProfile, TextSample
from pipeline.llm_tone_analyzer import analyze_tone_with_llm
from pipeline.persona_synthesizer import PersonaSynthesizer
from services.llm_service import get_llm_service

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(message)s")

async def test_llm_intelligence():
    print("\n" + "="*60)
    print("TESTING LLM-BASED PIPELINE INTELLIGENCE")
    print("="*60)

    llm = get_llm_service()
    health = llm.health_check(force=True)
    print(f"Active Model: {health['model']}")

    # 1. Test Tone Analysis (Casual Case)
    print("\n[TEST 1] Tone Analysis (Slang detection)")
    casual_text = [
        "BROOO i got such an amazing breakthrough, got this ML model to lwk get me 90+ pr-auc",
        "im crackeddd ngl, this emotion detection work is fire",
        "deadass just hit a new benchmark on mitigate-ai"
    ]
    tone_result = analyze_tone_with_llm(casual_text)
    print(f"Formality Score: {tone_result.get('formality_score')}")
    print(f"Slang Style: {tone_result.get('slang_style')}")
    print(f"Tone Guide: {tone_result.get('tone_description')}")

    # 2. Test Hook & Interest Extraction
    print("\n[TEST 2] Hook & Interest Extraction")
    profile = CleanedProfile(
        name="Arnav Sonavane",
        combined_text="\n".join(casual_text),
        experiences=[{
            "role": "Research Intern",
            "company": "Massachusetts Institute of Technology",
            "description": "worked on audio evals and emotion detection for mental health"
        }]
    )
    
    synthesizer = PersonaSynthesizer()
    
    # Test Hook Generation
    print("Refining hooks...")
    hooks = synthesizer._generate_hooks_with_llm(profile, "Research Intern", "MIT", ["audio evaluation", "emotion detection"])
    print("Hooks:")
    for h in (hooks or []):
        print(f" - {h}")

    # 3. Test Synthesis (Mapping & Identity)
    print("\n[TEST 3] Synthesis Mapping & Identity")
    # Simulate a CleanedProfile that should lead to "Arnav Sonavane"
    # and have skills/about from OCR sources
    from pipeline.data_cleaner import DataCleaner
    cleaner = DataCleaner()
    
    raw_results = [
        {
            "platform": "github",
            "success": True,
            "data": {"profile": {"name": "w2sgarnav", "company": "MIT"}},
            "metadata": {"source_type": "core"}
        },
        {
            "platform": "linkedin_manual",
            "success": True,
            "data": {
                "ocr_identity": {"name": "Arnav Sonavane", "role": "Research Intern", "company": "MIT"},
                "skills": ["ML", "Audio ML", "Python"],
                "about": "20, ML @stanfordnlp, ex @MIT..."
            },
            "raw_text": "Arnav Sonavane worked on audio evals",
            "metadata": {"source_type": "ocr_manual"}
        }
    ]
    
    cleaned = cleaner.clean(raw_results)
    persona = synthesizer.synthesize(cleaned, tone_result) # Mocking sig with tone_result keys for simplicity in test
    
    print(f"Persona Name: {persona.name}")
    print(f"Skills: {persona.skills}")
    print(f"About: {persona.about[:50]}...")

    # Assertions for sanity
    print("\n" + "="*60)
    print("VERIFICATION CHECKLIST:")
    print("="*60)
    
    checks = {
        "Name Resolved to Real (not username)": persona.name == "Arnav Sonavane",
        "Skills Field Populated": len(persona.skills) > 0,
        "About Field Populated": len(persona.about) > 0,
        "Specific Hooks Generated": len(hooks or []) > 0,
        "Specific Interests Found": len(interests or []) > 0 and "audio" in str(interests).lower()
    }
    
    for label, passed in checks.items():
        print(f"{'✓' if passed else '✗'} {label}")

if __name__ == "__main__":
    asyncio.run(test_llm_intelligence())
