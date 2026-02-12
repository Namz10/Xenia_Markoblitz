import json
import logging
from synthesis.outreach_engine import OutreachEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("debug")

def debug_persona(persona_path):
    with open(persona_path, "r") as f:
        persona = json.load(f)
    
    engine = OutreachEngine()
    
    logger.info(f"--- Debugging Persona: {persona_path} ---")
    logger.info(f"Basic Info: {persona.get('basic_info')}")
    logger.info(f"Platforms: {persona.get('metadata', {}).get('platforms_scraped')}")
    logger.info(f"Sources: {json.dumps(persona.get('metadata', {}).get('platform_sources'), indent=2)}")
    
    # Run calculation
    conf = engine._calculate_identity_confidence(persona)
    missing = engine._identify_missing_signals(persona)
    
    # Check signals
    corpus_stats = persona.get("metadata", {}).get("corpus_stats", {})
    total_chars = corpus_stats.get("total_chars", 0)
    is_sparse = total_chars < engine.SPARSE_CORPUS_THRESHOLD
    signals = engine._extract_high_confidence_signals(persona, is_sparse)
    
    logger.info(f"Calculated Confidence: {conf}")
    logger.info(f"Missing Signals: {missing}")
    logger.info(f"Extracted Signals: {json.dumps(signals, indent=2)}")
    
    # Check v5 authoritative flag
    platform_sources = persona.get("metadata", {}).get("platform_sources", {})
    has_auth_meta = any(v.get("type") == "primary" for v in platform_sources.values())
    has_auth_sig = any(s.get("authoritative") for s in signals.values() if isinstance(s, dict))
    logger.info(f"Has Auth Metadata: {has_auth_meta}")
    logger.info(f"Has Auth Signal: {has_auth_sig}")
    
    if conf < engine.IDENTITY_CONFIDENCE_THRESHOLD:
        logger.error("CONFIDENCE TOO LOW")
    else:
        logger.info("CONFIDENCE OK")

if __name__ == "__main__":
    import os
    # Find latest persona
    files = [f for f in os.listdir("output") if f.startswith("persona_satya") and f.endswith(".json")]
    if files:
        latest = sorted(files)[-1]
        debug_persona(os.path.join("output", latest))
    else:
        logger.error("No persona found")
