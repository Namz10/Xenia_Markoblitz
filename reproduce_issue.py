
import logging
from pipeline.data_cleaner import DataCleaner
from pipeline.schemas import CleanedProfile, LinguisticSignature, VerbosityProfile, EmojiProfile, SlangProfile, ToneClassification, IntensityLevel, BrevityPreference
from pipeline.persona_synthesizer import PersonaSynthesizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_data_flow():
    print("\n--- TEST 1: DataCleaner Flow ---")
    # Simulate output from OCR parser (flat dict)
    ocr_output = {
        "name": "Test User",
        "role": "ML Engineer",
        "company": "DeepMind",
        "skills": ["ML", "Audio ML", "Python"],
        "about": "20, ML @stanfordnlp...",
        "professional_interests": ["AI Safety"],
        "location": "London, UK"
    }

    # Simulate Main.py data construction
    data = ocr_output.copy()
    
    # Add nested structures required by DataCleaner identity extraction
    data["profile"] = {
        "name": ocr_output["name"],
        "role": ocr_output["role"],
        "company": ocr_output["company"],
        "location": ocr_output["location"],
        "about": ocr_output["about"]
    }
    
    data["ocr_identity"] = {
        "name": ocr_output["name"],
        "role": ocr_output["role"],
        "company": ocr_output["company"]
    }
    
    scraper_output = [
        {
            "platform": "linkedin_manual",
            "data": data,
            "success": True,
            "raw_text": "Test User\nML Engineer at DeepMind\nSkills: ML, Audio ML, Python\nAbout: 20, ML @stanfordnlp..."
        }
    ]

    cleaner = DataCleaner()
    profile = cleaner.clean(scraper_output)

    print(f"DataCleaner Skills: {profile.skills}")
    assert "ML" in profile.skills, "DataCleaner Skills extraction failed!"
    print("✅ DataCleaner verified!")

    print("\n--- TEST 2: PersonaSynthesizer Skill Inference ---")
    
    # Create a profile with NO explicit skills, but text description
    profile_no_skills = CleanedProfile(
        name="Infer User",
        about="I love coding in Rust and Go. Expert in Kubernetes.",
        skills=[], # Empty explicit skills
        raw_platform_data={}
    )
    
    sig = LinguisticSignature(
         technical_jargon=["latency", "throughput"]
    )
    
    synthesizer = PersonaSynthesizer()
    persona = synthesizer.synthesize(profile_no_skills, sig)
    
    print(f"Synthesized Skills: {persona.skills}")
    
    # Check Inference
    assert "Rust" in persona.skills, "Failed to infer Rust from bio"
    assert "Go" in persona.skills, "Failed to infer Go from bio"
    assert "Kubernetes" in persona.skills, "Failed to infer Kubernetes from bio"
    
    # Check Jargon Merge
    assert "latency" in persona.skills, "Failed to merge technical jargon 'latency'"
    
    print("✅ PersonaSynthesizer verified!")

if __name__ == "__main__":
    try:
        test_data_flow()
    except AssertionError as e:
        print(f"\n❌ Verification FAILED: {e}")
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
        import traceback
        traceback.print_exc()
