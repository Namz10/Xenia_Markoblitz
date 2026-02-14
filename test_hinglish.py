
import logging
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent))

from pipeline.linguistic_engine import LinguisticEngine
from pipeline.schemas import CleanedProfile, TextSample

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_hinglish():
    engine = LinguisticEngine()
    
    test_cases = [
        {
            "name": "Hinglish Mix",
            "text": "Nikla kya? Ek chhota sa preprocessing change... phir se... kyu hai?",
            "expected": True
        },
        {
            "name": "Pure English",
            "text": "I really like the new features in Python 3.13, especially the nogil part.",
            "expected": False
        },
        {
            "name": "Single Token (Should be False)",
            "text": "Bhai, this is interesting.",
            "expected": False
        },
        {
            "name": "Two Tokens",
            "text": "Bhai, kya scene hai?",
            "expected": True
        }
    ]
    
    for case in test_cases:
        logger.info(f"\nTesting: {case['name']}")
        logger.info(f"Input: {case['text']}")
        prof = engine._detect_hinglish(case['text'])
        logger.info(f"Detected: {prof.detected} (Confidence: {prof.confidence})")
        logger.info(f"Evidence: {prof.evidence}")
        
        if prof.detected == case['expected']:
            logger.info("✅ PASS")
        else:
            logger.info("❌ FAIL")

if __name__ == "__main__":
    test_hinglish()
