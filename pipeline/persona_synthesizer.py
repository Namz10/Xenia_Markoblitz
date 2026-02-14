"""
Stage 3 — Persona Synthesis Layer.

Fuses CleanedProfile + LinguisticSignature into a production-ready
PersonaProfile with inferred seniority, industry, communication
preferences, outreach hooks, and a tone-mirroring guide for
downstream LLM consumption.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Set
import re

from pipeline.config import PIPELINE_VERSION, SOURCE_PRIORITY
from services.llm_service import get_llm_service
from pipeline.schemas import (
    BrevityPreference,
    CleanedProfile,
    CommunicationPreferences,
    IntensityLevel,
    LinguisticSignature,
    PersonaProfile,
    ToneClassification,
)
from analysis.identity_extractor import extract_identity
from analysis.topic_synthesis import (
    filter_low_signal_tokens,
    synthesize_topics,
    deduplicate_topics,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

class PersonaSynthesizer:
    """Assemble a PersonaProfile from cleaned data + linguistic signature."""

    def synthesize(
        self,
        profile: CleanedProfile,
        signature: LinguisticSignature,
    ) -> PersonaProfile:
        """
        Main synthesis entry point.
        """
        logger.info("[PERSONA INPUT]")
        logger.info(profile)
        # ── Extract identity from LinkedIn text (if role/company missing) ───
        role, company = self._safe_call("_extract_identity_fallback", (profile.role, profile.company), profile)
        
        # ── Experience History Integration ────────────────────────────────
        experiences = profile.experiences or []
        experiences = self._normalize_experience_order(experiences)
        
        # ── Identity Priority: Experience Wins ──────────────────────────
        current_role, current_company = self._extract_current_role(experiences)
        
        final_role = current_role if current_role else (role or profile.role)
        final_company = current_company if current_company else (company or profile.company)

        # ── Inferred fields ──────────────────────────────────────────────
        # Capture enhanced skills (manual + inference)
        extracted_skills = self._extract_skills(profile)
        
        # Merge technical jargon into skills (treat jargon as implicit skills)
        # e.g. "latency optimization" -> skill
        final_skills = list(set(extracted_skills + signature.technical_jargon))
        
        seniority = self._safe_call(
            "_infer_seniority_enhanced",
            "Professional",
            final_role
        )
        industry = self._safe_call(
            "_infer_industry_enhanced",
            "general",
            final_skills,
            signature.technical_jargon,
            final_company,
            experiences
        )

        # ── Communication preferences ────────────────────────────────────
        comm = self._safe_call("_build_communication_prefs", CommunicationPreferences(), signature, profile)

        # ── Interests & pain points ──────────────────────────────────────
        # Try LLM Interest Extraction FIRST (MAJOR)
        prof_interests, personal_interests, pain_points = self._safe_call(
            "_extract_interests_with_llm",
            (None, None, None),
            profile, experiences
        )
        
        # Fallback to Regex if LLM failed
        if prof_interests is None:
            logger.warning("LLM Interest Extraction failed, falling back to Regex")
            prof_interests, personal_interests, pain_points = self._safe_call(
                "_extract_interests",
                ([], [], []),
                profile, signature, experiences
            )

        # ── Engagement signals ───────────────────────────────────────────
        preferred_platforms, activity_level, response_patterns = self._safe_call(
            "_extract_engagement",
            ([], {}, []),
            profile
        )

        # ── Outreach hooks ───────────────────────────────────────────────
        # Try LLM Hook Generation FIRST (MAJOR)
        hooks = self._safe_call(
            "_generate_hooks_with_llm",
            None,
            profile, final_role, final_company, prof_interests
        )
        
        # Fallback to Template if LLM failed
        if hooks is None:
            logger.warning("LLM Hook Generation failed, falling back to Template")
            hooks = self._safe_call(
                "_build_outreach_hooks_enhanced",
                [],
                profile, signature, prof_interests, pain_points, final_role, final_company
            )

        # ── Tone mirroring guide ─────────────────────────────────────────
        mirror_guide = self._safe_call("_build_tone_guide", "Maintain a professional tone.", signature, comm)

        persona = PersonaProfile(
            # Identity (use extracted fallback if original is missing)
            name=profile.name or "Unknown",
            role=final_role,
            company=final_company,
            seniority=seniority,
            industry=industry,
            location=profile.location,
            # Handles
            linkedin_url=profile.linkedin_url,
            twitter_handle=profile.twitter_handle,
            github_username=profile.github_username,
            # Communication
            communication=comm,
            # Interests
            professional_interests=prof_interests[:15],
            experience_summary=experiences,
            personal_interests=personal_interests[:10],
            pain_points=pain_points[:10],
            skills=final_skills[:15],  # Use the enhanced + merged skills list
            about=profile.about,
            technical_jargon=signature.technical_jargon[:15],
            # Engagement
            preferred_platforms=preferred_platforms,
            activity_level=activity_level,
            response_patterns=response_patterns,
            # Outreach
            outreach_hooks=hooks[:8],
            tone_mirroring_guide=mirror_guide,
            # Metadata
            platforms_scraped=profile.platforms_present,
            corpus_char_count=profile.total_chars,
            is_mock=profile.is_mock,
            generated_at=datetime.utcnow(),
            pipeline_version=PIPELINE_VERSION,
        )

        logger.info("[FINAL PERSONA]")
        logger.info(persona)
        return persona

    def _safe_call(self, method_name: str, default=None, *args, **kwargs):
        """Safe wrapper for internal method calls to prevent crashes."""
        try:
            func = getattr(self, method_name, None)
            if func:
                return func(*args, **kwargs)
            logger.warning("Method %s not found on PersonaSynthesizer", method_name)
            return default
        except Exception as e:
            logger.warning("Safe call failed for %s: %s", method_name, str(e))
            return default

    # ─── Communication Preferences ──────────────────────────────────────

    def _build_communication_prefs(
        self, sig: LinguisticSignature, profile: CleanedProfile,
    ) -> CommunicationPreferences:
        """Build channel-aware communication DNA."""
        channel_tones = _suggest_channel_tones(sig.tone, sig.emoji.style, sig.slang.style)

        return CommunicationPreferences(
            tone=sig.tone,
            formality_score=sig.formality_score,
            emoji_style=sig.emoji.style,
            slang_style=sig.slang.style,
            brevity_preference=sig.verbosity.brevity_preference,
            avg_sentence_length=sig.avg_sentence_length,
            language_hints=profile.language_hint,
            hinglish_detected=sig.hinglish.detected,
            preferred_channel_tones=channel_tones,
        )

    # ─── Interest Extraction ────────────────────────────────────────────

    def _extract_interests(
        self,
        profile: CleanedProfile,
        signature: LinguisticSignature,
        experiences: List[Dict[str, str]] = None,
    ) -> tuple:
        """Extract professional / personal interests and pain points with filtering."""
        professional: Set[str] = set()
        personal: Set[str] = set()
        pain_points: Set[str] = set()

        for platform, data in profile.raw_platform_data.items():
            if platform == "github":
                for tech in data.get("tech_stack", []):
                    professional.add(tech)
                for repo in data.get("top_repos", [])[:5]:
                    for topic in repo.get("topics", []):
                        professional.add(topic)

            elif platform == "twitter":
                analysis = data.get("analysis", {})
                for tag in analysis.get("top_hashtags", []):
                    professional.add(tag)
                for tweet in data.get("tweets", []):
                    text = tweet.get("text", "").lower()
                    _PAIN_KW = [
                        "struggle", "problem", "issue", "frustrated",
                        "annoying", "wish", "need", "looking for",
                        "anyone know", "help",
                    ]
                    if any(kw in text for kw in _PAIN_KW):
                        pain_points.add(text[:80].strip())

            elif platform == "linkedin" or platform == "linkedin_manual":
                for skill in data.get("skills", []):
                    professional.add(skill)
                # Also capture professional_interests explicitly if present (added by OCR parser)
                for interest in data.get("professional_interests", []):
                    professional.add(interest)

            elif platform == "company":
                signals = data.get("signals", {})
                for indicator in signals.get("growth_indicators", []):
                    pain_points.add(indicator)

        # Technical jargon → professional
        for term in signature.technical_jargon:
            professional.add(term)
            
        # ── Merge from Experience descriptions ──────────────────────────
        if experiences:
            _EXP_KEYWORDS = ["ai", "llm", "backend", "architecture", "data", "java", "cloud", "aws", "react", "node"]
            for exp in experiences:
                desc = exp.get("description", "").lower()
                for kw in _EXP_KEYWORDS:
                    if kw in desc:
                        professional.add(kw)

        # ── CRITICAL: Filter low-signal tokens and synthesize topics ──────
        raw_tokens = list(professional)
        filtered = filter_low_signal_tokens(raw_tokens)
        topics = synthesize_topics(filtered)
        final_topics = deduplicate_topics(topics)
        
        logger.debug(
            "Interest synthesis: %d raw → %d filtered → %d topics",
            len(raw_tokens), len(filtered), len(final_topics)
        )

        return (
            final_topics,  # Synthesized high-level topics instead of raw tokens
            sorted(personal),
            sorted(pain_points),
        )

    def _extract_skills(self, profile: CleanedProfile) -> List[str]:
        """
        Pull skill keywords from available data with fallback inference.
        Checks:
        1. Explicit skills from LinkedIn (scraped or manual OCR)
        2. GitHub tech stack
        3. Inference from bio/experience if explicit skills missing
        """
        skills: Set[str] = set()
        
        # 1. Explicit sources
        for plat, data in profile.raw_platform_data.items():
            if plat in ["linkedin", "linkedin_manual"]:
                for s in data.get("skills", []):
                    skills.add(s)
            elif plat == "github":
                for s in data.get("tech_stack", []):
                    # GitHub tech stack can be noisy, maybe filter short ones?
                    skills.add(s)

        # 2. Inference Fallback (if few skills found)
        if len(skills) < 3:
            logger.info("Few explicit skills found (%d). Inferring from text...", len(skills))
            text_corpus = (profile.about or "") + " "
            if profile.experiences:
                text_corpus += " ".join([e.get("description", "") for e in profile.experiences])
            
            # Common tech keywords to scan for
            _INFERENCE_KEYWORDS = [
                "Python", "Java", "C++", "C#", "JavaScript", "TypeScript", "React", "Node.js", 
                "AWS", "Azure", "GCP", "Docker", "Kubernetes", "SQL", "NoSQL", "MongoDB", 
                "PostgreSQL", "Redis", "Kafka", "TensorFlow", "PyTorch", "Keras", "Scikit-learn",
                "Pandas", "NumPy", "NLP", "LLM", "Generative AI", "Computer Vision",
                "Git", "CI/CD", "Linux", "Bash", "Go", "Rust", "Swift", "Kotlin", "Flutter"
            ]
            
            for fluid_kw in _INFERENCE_KEYWORDS:
                # regex word boundary check
                if re.search(rf"\b{re.escape(fluid_kw)}\b", text_corpus, re.IGNORECASE):
                    skills.add(fluid_kw)

        return list(skills)
    
    def _extract_experience_summary(self, profile: CleanedProfile) -> List[Dict[str, str]]:
        """Retrieve experience summary from cleaned profile."""
        if profile.experiences:
            return profile.experiences
        
        # Fallback to raw data if for some reason schema mapping failed
        manual_data = profile.raw_platform_data.get("linkedin_manual", {})
        return manual_data.get("ocr_experiences", [])
        
        # 2. Could parse LinkedIn 'experience' section if available structurally
        # (Not implemented in V1 scraper, but placeholder logic)
        return []
    def _extract_identity_fallback(self, profile: CleanedProfile) -> tuple:
        """
        Extract role/company from LinkedIn text if not already present.
        Priority:
        1. Manual/OCR extracted identity (if available in raw data)
        2. Existing profile role/company
        3. Regex extraction from LinkedIn headline/about
        """
        # 1. Check for OCR-extracted identity in raw data
        manual_data = profile.raw_platform_data.get("linkedin_manual", {})
        ocr_identity = manual_data.get("ocr_identity", {})
        
        ocr_role = ocr_identity.get("role")
        ocr_company = ocr_identity.get("company")
        
        # If we have OCR data, use it to fill gaps
        # We prefer OCR over nothing, but maybe not over a verified LinkedIn scrape?
        # The prompt says: "if manual or OCR name exists, it should override other sources."
        # So we should probably return it here if available.
        if ocr_role or ocr_company:
             return (ocr_role or profile.role), (ocr_company or profile.company)

        # 2. If already have both from main cleaning, no fallback needed
        if profile.role and profile.company:
            return profile.role, profile.company
        
        # 3. Try to extract from LinkedIn text (Regex fallback)
        linkedin_text = ""
        linkedin_data = profile.raw_platform_data.get("linkedin", {})
        if linkedin_data:
            # Try headline first
            linkedin_text = linkedin_data.get("headline", "")
            if not linkedin_text:
                # Try about section
                linkedin_text = linkedin_data.get("about", "")
        
        # Also check manual LinkedIn input text if we didn't find specific OCR fields
        if not linkedin_text and manual_data:
            linkedin_text = manual_data.get("raw_text", "")
        
        if linkedin_text:
            role, company = extract_identity(linkedin_text)
            logger.debug(
                "Identity extraction fallback: role=%s, company=%s", 
                role, company
            )
            return role, company
        
        return None, None

    # ─── Engagement Extraction ──────────────────────────────────────────

    def _extract_engagement(
        self, profile: CleanedProfile,
    ) -> tuple:
        """Derive platform activity signals."""
        activity: Dict[str, str] = {}
        response_patterns: List[str] = []

        for platform, data in profile.raw_platform_data.items():
            if platform == "twitter":
                analysis = data.get("analysis", {})
                tc = analysis.get("tweet_count", 0)
                level = "high" if tc > 10 else "moderate" if tc > 3 else "low"
                activity["twitter"] = level
                if analysis.get("reply_ratio", 0) > 0.3:
                    response_patterns.append("Active in Twitter conversations")

            elif platform == "linkedin":
                pc = data.get("engagement", {}).get("post_count", 0)
                activity["linkedin"] = (
                    "high" if pc > 5 else "moderate" if pc > 0 else "low"
                )

            elif platform == "github":
                eng = data.get("open_source_engagement", {})
                activity["github"] = eng.get("tier", "unknown")
                if eng.get("score", 0) > 50:
                    response_patterns.append(
                        "Active OSS contributor — technical conversations welcome"
                    )

        # Rank by activity level
        _level_rank = {"high": 3, "active": 3, "elite": 4, "moderate": 2, "casual": 1, "low": 0, "unknown": 0}
        ranked = sorted(
            activity.items(),
            key=lambda x: _level_rank.get(x[1], 0),
            reverse=True,
        )
        preferred = [p for p, _ in ranked]

        if not response_patterns:
            response_patterns = ["Insufficient data for pattern detection"]

        return preferred, activity, response_patterns

    # ─── Outreach Hooks ─────────────────────────────────────────────────

    def _build_outreach_hooks_enhanced(
        self,
        profile: CleanedProfile,
        sig: LinguisticSignature,
        interests: List[str],
        pain_points: List[str],
        fallback_role: str = "",
        fallback_company: str = "",
    ) -> List[str]:
        """Generate verified conversation starters for downstream LLM. PRIORITIZES ROLE."""
        hooks: List[str] = []
        
        final_role = fallback_role or profile.role
        final_company = fallback_company or profile.company

        # ── PRIMARY HOOK: Professional Context ──────────────────────────
        if profile.experiences:
            # Current Role
            role, company = self._extract_current_role(profile.experiences)
            hook = self._format_hook_phrase(role, company)
            if hook:
                hooks.append(hook)
            
            # Top 2 past roles
            for exp in profile.experiences[1:3]:
                p_role = exp.get("role", "")
                p_company = exp.get("company", "")
                hook = self._format_hook_phrase(p_role, p_company)
                if hook:
                    hooks.append(hook)
        elif final_role:
            hook = self._format_hook_phrase(final_role, final_company)
            if hook:
                hooks.append(hook)

        # Hooks from professional interests
        if interests:
            hooks.append(f"Noticed your interest in {interests[0]}")
        if len(interests) > 2:
            hooks.append(
                f"Saw your focus on {interests[1]} and {interests[2]}"
            )

        # Hooks from pain points
        if pain_points:
            hooks.append(f"Address their concern: '{pain_points[0][:60]}'")

        # Hooks from technical jargon
        if sig.technical_jargon:
            hooks.append(
                f"Validation: Reference their expertise in {sig.technical_jargon[0]}"
            )

        return hooks

    def _generate_hooks_with_llm(
        self,
        profile: CleanedProfile,
        role: str,
        company: str,
        interests: List[str]
    ) -> Optional[List[str]]:
        """Generate contextual hooks using local LLM (Phase 3)."""
        llm = get_llm_service()
        
        name = profile.name or "Unknown"
        skills = interests[:6] # Use interests as proxy for skills/focus
        history = profile.experiences[0].get("description", "") if profile.experiences else ""

        prompt = f"""Generate 4 specific outreach hooks for this person. Return ONLY JSON array.
PROFILE: Name: {name} Current: {role} at {company} Focus: {', '.join(skills)} Past work: {history}

RULES:
TIER 1 (BEST): Reference skills + institution Example: "Your audio ML + NLP work at MIT"
TIER 2 (OK): Reference specific past work Example: "Your audio evaluation work at smallestai"
TIER 3 (FALLBACK): Role + company Example: "Your role as Research Intern at MIT"

NEVER use: "I came across your profile", "your work caught my attention"
Generate 4 hooks prioritizing Tier 1, return as JSON array:
["hook1", "hook2", "hook3", "hook4"]

JSON:"""

        try:
            response = llm.generate(
                prompt=prompt,
                temperature=0.7, # A bit more creative for hooks
                max_tokens=500,
                system="You are an expert sales personalizer. Return ONLY JSON array."
            )
            import json
            import re
            # Simple extractor
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                hooks = json.loads(json_match.group(0))
                if isinstance(hooks, list) and len(hooks) > 0:
                    return hooks
            return None
        except Exception as e:
            logger.error(f"LLM Hook generation failed: {e}")
            return None

    def _extract_interests_with_llm(
        self,
        profile: CleanedProfile,
        experiences: List[Dict]
    ) -> tuple:
        """Extract specific interest topics using local LLM (Phase 4)."""
        llm = get_llm_service()
        
        # Combine relevant context
        text_context = f"BIO: {profile.about or profile.combined_text[:1000]}\n"
        for exp in experiences[:3]:
            text_context += f"ROLE: {exp.get('role')} @ {exp.get('company')}\nDESC: {exp.get('description', '')[:500]}\n"
            
        prompt = f"""Extract 6 specific professional interests from this text. Return ONLY JSON array.
TEXT:
{text_context}

RULES:
1. Be SPECIFIC, not generic.
   ✓ GOOD: "audio evaluation", "emotion detection", "computational biology", "low-level networking"
   ✗ BAD: "AI research", "python", "machine learning", "tech", "coding"
2. Focus on: research areas, technical domains, specialized tools, industry problems.
3. Extract from project descriptions and specific work. Example: "worked on audio evals" -> "audio evaluation"
4. Return exactly 6 specific interests as a JSON string array.

JSON:"""

        try:
            response = llm.generate(
                prompt=prompt,
                temperature=0.1,
                max_tokens=500,
                system="You are a data extraction agent. Return ONLY JSON array."
            )
            import json
            import re
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                interests = json.loads(json_match.group(0))
                if isinstance(interests, list) and len(interests) > 0:
                    # Return formatted as (professional, personal, pain_points)
                    # We'll put them mostly in 'professional' for now as LLM focuses on those
                    return interests, [], []
            return None, None, None
        except Exception as e:
            logger.error(f"LLM Interest extraction failed: {e}")
            return None, None, None

    # ─── Tone Mirroring Guide ───────────────────────────────────────────

    def _build_tone_guide(
        self, sig: LinguisticSignature, comm: CommunicationPreferences,
    ) -> str:
        """
        Generate a natural-language instruction for LLM tone matching.

        This is the key bridge between persona analysis and message generation.
        """
        parts: List[str] = []

        # Core tone
        tone_desc = {
            ToneClassification.FORMAL: "formal and professional, avoiding colloquialisms",
            ToneClassification.PROFESSIONAL: "professional but approachable",
            ToneClassification.CASUAL: "casual and conversational, like texting a friend",
            ToneClassification.MIXED: "semi-formal with occasional casual touches",
        }
        parts.append(f"Write in a {tone_desc.get(sig.tone, 'professional')} tone.")

        # Sentence length
        if sig.avg_sentence_length > 20:
            parts.append("Use longer, detailed sentences.")
        elif sig.avg_sentence_length < 10:
            parts.append("Keep sentences short and punchy.")

        # Emoji guidance
        if sig.emoji.style == IntensityLevel.HEAVY:
            parts.append("Use emojis liberally — they resonate with this person.")
        elif sig.emoji.style == IntensityLevel.MODERATE:
            parts.append("Include 1–2 relevant emojis to match their style.")
        else:
            parts.append("Avoid emojis; this person doesn't use them.")

        # Slang guidance
        if sig.slang.style in (IntensityLevel.HEAVY, IntensityLevel.MODERATE):
            parts.append("Use casual internet slang where natural (e.g. 'tbh', 'ngl').")
        else:
            parts.append("Avoid slang and abbreviations.")

        # Hinglish guidance
        if sig.hinglish.detected and sig.hinglish.confidence > 0.5:
            parts.append("This person uses Hinglish — mixing Hindi and English is appropriate.")

        # Verbosity
        if comm.brevity_preference == BrevityPreference.CONCISE:
            parts.append("Keep the message very concise — 2–3 sentences max.")
        elif comm.brevity_preference == BrevityPreference.VERBOSE:
            parts.append("A longer, detailed message is acceptable.")

        return " ".join(parts)


    def _infer_seniority_enhanced(self, role: str, experiences: List[Dict] = None) -> str:
        if not role:
            return "Professional"

        role_lower = role.lower()

        if any(x in role_lower for x in [
            "founder", "senior", "lead", "principal", "head", "architect", "vp", "director"
        ]):
            return "Senior"

        if any(x in role_lower for x in [
            "intern", "student", "trainee"
        ]):
            return "Student / Early Career"
            
        # If unknown or generic, check past experience roles
        if experiences:
            for exp in experiences:
                exp_role = exp.get("role", "")
                if any(x in exp_role.lower() for x in ["founder", "senior", "lead", "head"]):
                    return "Senior"

        return "Professional"

    def _infer_industry_enhanced(
        self, skills: List[str], jargon: List[str], company: str, experiences: List[Dict] = None
    ) -> str:
        """Infer industry with fallback to experience descriptions."""
        base_industry = self._infer_industry(" ".join(skills + jargon))
        
        if base_industry == "general" and experiences:
            combined_desc = " ".join([e.get("description", "").lower() for e in experiences])
            return self._infer_industry(combined_desc)
                
        return base_industry

    def _infer_industry(self, text: str) -> str:
        if not text:
            return "general"

        text = text.lower()
        if any(k in text for k in ["ai", "ml", "llm", "data", "machine learning", "nlp"]):
            return "AI / Data"

        if any(k in text for k in ["fintech", "bank", "payments", "financial", "crypto"]):
            return "Fintech"

        return "general"

    def _build_outreach_hooks(self, *args, **kwargs) -> List[str]:
        """Simple version of outreach hooks for safety."""
        return ["Acknowledgement: Connection based on shared background"]

    def _merge_interests(self, *args, **kwargs) -> List[str]:
        """Simple merge function for safety."""
        return []

    def _extract_current_role(self, experiences: List[Dict[str, str]]) -> Tuple[str, str]:
        """Get current role/company from most recent experience."""
        if not experiences:
            return "", ""
        current = experiences[0]
        return current.get("role", ""), current.get("company", "")

    def _normalize_experience_order(self, experiences: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Ensure newest experience is first."""
        if not experiences:
            return experiences
        
        # User requested end_date sorting if available.
        if any("end_date" in exp for exp in experiences):
             experiences = sorted(
                experiences,
                key=lambda x: x.get("end_date", ""),
                reverse=True,
            )
        return experiences

    def _format_hook_phrase(self, role: str, company: str) -> str:
        """Helper to create consistent hook strings."""
        if role and company:
            return f"Saw you're the {role} at {company}"
        elif role:
            return f"Saw you're working as {role}"
        return ""


# ═══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _infer_seniority(role: str) -> str:
    """Rule-based seniority inference from role string."""
    if not role:
        return "Professional"
    r = role.lower()
    if any(w in r for w in ["ceo", "cto", "cfo", "coo", "vp", "president", "founder", "co-founder", "director", "partner", "head of"]):
        return "Executive"
    if any(w in r for w in ["senior", "sr.", "sr ", "lead", "principal", "staff", "architect", "manager"]):
        return "Senior"
    if any(w in r for w in ["junior", "jr.", "jr ", "intern", "trainee", "associate", "entry"]):
        return "Junior"
    if any(w in r for w in ["student", "undergraduate", "postgrad", "phd", "researcher"]):
        return "Student"
    return "Professional"


def _infer_industry(
    skills: List[str], jargon: List[str], company: str,
) -> str:
    """
    Infer industry from skill/jargon overlap with known tech domains.
    """
    from pipeline.linguistic_engine import _TECH_DOMAINS

    domain_scores: Dict[str, int] = {}
    all_terms = set(s.lower() for s in skills) | set(j.lower() for j in jargon)

    for domain, terms in _TECH_DOMAINS.items():
        overlap = len(all_terms & terms)
        if overlap > 0:
            domain_scores[domain] = overlap

    if not domain_scores:
        return "general"

    return max(domain_scores, key=domain_scores.get)



def _suggest_channel_tones(
    base_tone: ToneClassification,
    emoji_style: IntensityLevel,
    slang_style: IntensityLevel,
) -> Dict[str, str]:
    """
    Map each outreach channel to a suggested tone based on persona.

    Channels like WhatsApp/Instagram skew casual;
    Email/LinkedIn skew formal; SMS is always constrained.
    """
    base = base_tone.value

    # Channel-specific overrides
    channel_map: Dict[str, str] = {
        "email": base if base != "casual" else "professional",
        "linkedin_dm": "professional" if base == "casual" else base,
        "whatsapp": "casual" if base in ("casual", "mixed") else "professional",
        "sms": "concise-" + ("casual" if base in ("casual", "mixed") else "professional"),
        "instagram_dm": "casual" if base in ("casual", "mixed") else "mixed",
    }

    # If person uses emojis, nudge WhatsApp/Instagram toward casual
    if emoji_style in (IntensityLevel.HEAVY, IntensityLevel.MODERATE):
        channel_map["whatsapp"] = "casual"
        channel_map["instagram_dm"] = "casual"

    return channel_map
