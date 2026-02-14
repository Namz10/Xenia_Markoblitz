
import asyncio
import logging
from services.llm_service import get_llm_service
from pipeline.ocr_parser import parse_ocr_to_structured_json

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(message)s")

async def test_extraction():
    ocr_text = """Arnav Sonavane @ He/tim - ist
20, ML @stanfordnlp, ex @MIT, @Harvard, @join_ef, @ex smallest.ai
Research Intern
Massachusetts Institute of Technology
worked on audio evals and emotion detection
BROOO i got such an amazing breakthrough, got this ML model to lwk get me 90+ pr-auc"""

    print("\n" + "="*60)
    print("TESTING HIGH-FIDELITY OCR PARSER")
    print("="*60)
    
    llm = get_llm_service()
    # Check if qwen is ready
    health = llm.health_check(force=True)
    print(f"Active Model: {health['model']}")
    
    print("\nSending OCR text to LLM...")
    result = parse_ocr_to_structured_json(ocr_text, llm)
    
    print("\n" + "="*60)
    print("PARSED OUTPUT:")
    print("="*60)
    import json
    print(json.dumps(result, indent=2))
    
    # Assertions
    print("\n" + "="*60)
    print("VERIFICATION CHECKLIST:")
    print("="*60)
    
    checks = {
        "Real Name Extracted": result.get("name") == "Arnav Sonavane",
        "Role Extracted": "Research Intern" in result.get("current_role", ""),
        "Company Extracted": "Massachusetts Institute of Technology" in result.get("current_company", ""),
        "Skills Found": len(result.get("skills", [])) > 0,
        "Audio Evals Skill Found": any("audio" in s.lower() for s in result.get("skills", [])),
        "Technical Jargon / Interests": len(result.get("professional_interests", [])) > 0
    }
    
    for label, passed in checks.items():
        print(f"{'✓' if passed else '✗'} {label}")

if __name__ == "__main__":
    asyncio.run(test_extraction())
