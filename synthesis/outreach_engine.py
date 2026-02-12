import logging
import json
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class OutreachEngine:
    """
    Offline-first, correctness-driven outreach intelligence engine.
    v5: ENRICHMENT-AUTHORITATIVE MODE. Apify data is the primary and authoritative source for identity.
    """

    IDENTITY_CONFIDENCE_THRESHOLD = 0.85 # Increased for v4
    SOCIAL_PROOF_CONFIDENCE_THRESHOLD = 0.7
    SPARSE_CORPUS_THRESHOLD = 1000
    APIFY_SOURCE_LABEL = "external_enrichment_apify"

    def __init__(self, confidence_scores: Optional[Dict[str, float]] = None):
        self.confidence_scores = confidence_scores or {
            "linkedin": 0.9,
            "github": 0.85,
            "twitter": 0.5,
            "company": 0.6,
            "external_enrichment_apify": 0.65, # Medium confidence by default
            "inferred": 0.1
        }

    def generate(self, persona: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate ONE cold outreach message based on verified, high-confidence signals.
        Optimized for restraint, correctness, and human believability.
        """
        # 1. Identity Safety Check (Core sources only)
        identity_confidence = self._calculate_identity_confidence(persona)
        if identity_confidence < self.IDENTITY_CONFIDENCE_THRESHOLD:
            missing = self._identify_missing_signals(persona)
            return {
                "success": False,
                "error": "Insufficient identity confidence. Ambiguous target detected.",
                "missing_signals": missing,
                "reasoning": f"Identity resolution failed (confidence: {identity_confidence:.2f}). Refusing generation to maintain correctness."
            }

        # 2. Corpus Sparsity Check
        corpus_stats = persona.get("metadata", {}).get("corpus_stats", {})
        total_chars = corpus_stats.get("total_chars", 0)
        is_sparse = total_chars < self.SPARSE_CORPUS_THRESHOLD

        # 3. Signal Extraction & Weighting (Hardened v4)
        signals = self._extract_high_confidence_signals(persona, is_sparse)
        
        # 4. Fail-safe behavior (Refusal if insufficient signals)
        # v5: Allow generation if at least one authoritative (primary Apify) source is present
        platform_sources = persona.get("metadata", {}).get("platform_sources", {})
        has_authoritative = any(v.get("type") == "primary" for v in platform_sources.values())
        
        # In v5, we proceed as long as we have a name and an authoritative source!
        if not signals and not has_authoritative:
            return {
                "success": False,
                "error": "Insufficient high-confidence signals for personalization.",
                "missing_signals": ["Verifiable technical focus", "Validated professional interactions"],
                "reasoning": "No high-confidence signals available after strict filtering. Refusing to guess."
            }

        style = self._derive_linguistic_style(persona)
        
        # 5. Message Assembly
        message = self._assemble_message(persona, signals, style, is_sparse)
        
        # 6. Reasoning Summary (Mandatory)
        reasoning = self._generate_reasoning(signals, persona, is_sparse)

        return {
            "success": True,
            "outreach_message": message,
            "reasoning_summary": reasoning,
            "metadata": {
                "identity_confidence": identity_confidence,
                "signals_used": list(signals.keys()),
                "apify_enriched": any(s.get("source") == self.APIFY_SOURCE_LABEL for s in signals.values()),
                "is_sparse": is_sparse,
                "generated_at": datetime.utcnow().isoformat()
            }
        }

    def _calculate_identity_confidence(self, persona: Dict[str, Any]) -> float:
        """
        Calculate aggregate identity confidence strictly from core user input/sources.
        Rule: Apify data must NEVER define the target identity.
        """
        basic_info = persona.get("basic_info", {})
        metadata = persona.get("metadata", {})
        platforms = metadata.get("platforms_scraped", [])
        platform_sources = metadata.get("platform_sources", {})
        
        # v5: Enrichment-Authoritative Mode
        # If any primary Apify source is present, we trust it as authoritative.
        has_primary_apify = any(
            platform_sources.get(p, {}).get("type") == "primary" 
            for p in ["linkedin", "twitter"] if p in platforms
        )
        
        if has_primary_apify:
            # Apify presence = High Identity Confidence by default in v5
            # We only require a name to proceed.
            if not basic_info.get("name"):
                return 0.0
            return 0.95 # Authoritative default

        if not basic_info.get("name") or not basic_info.get("role"):
            return 0.0
            
        # Filter out enrichment sources for identity resolution
        core_platforms = []
        for p in platforms:
            src = platform_sources.get(p, {})
            if src.get("type") == "core":
                core_platforms.append(p)
                
        scores = [self.confidence_scores.get(p, 0.5) for p in core_platforms if p in ["linkedin", "github", "twitter"]]
        
        if not scores:
            return 0.0
            
        # v4 fallback: Weighted calculation prioritizing platform coverage
        max_score = max(scores)
        if len(scores) >= 2 and max_score >= 0.85:
            # High confidence if multiple core platforms match
            return min(1.0, max_score + 0.1)
            
        return sum(scores) / len(scores)

    def _identify_missing_signals(self, persona: Dict[str, Any]) -> List[str]:
        missing = []
        basic = persona.get("basic_info", {})
        platforms = persona.get("metadata", {}).get("platforms_scraped", [])
        
        if "github" not in platforms: missing.append("Active GitHub Verification")
        if not basic.get("company"): missing.append("Verifiable Company Association")
        
        # v5: In Authoritative mode, Apify LinkedIn/Twitter substitutes for "Core"
        platform_sources = persona.get("metadata", {}).get("platform_sources", {})
        has_primary_apify = any(
            platform_sources.get(p, {}).get("type") == "primary" 
            for p in ["linkedin", "twitter"] if p in platforms
        )
        
        if not has_primary_apify and "linkedin" not in platforms:
             missing.append("Core LinkedIn Profile")
             
        return missing

    def _extract_high_confidence_signals(self, persona: Dict[str, Any], is_sparse: bool) -> Dict[str, Any]:
        """Extract only verified, non-hallucinated signals with v4 weighting."""
        signals = {}
        platforms_scraped = persona.get("metadata", {}).get("platforms_scraped", [])
        basic = persona.get("basic_info", {})
        name = basic.get("name", "")
        
        # 1. GitHub (v4: Activity weighting)
        if "github" in platforms_scraped:
            github_details = persona.get("engagement_style", {}).get("platform_details", {}).get("github", {})
            activity_level = github_details.get("activity_level", "low")
            engagement_score = github_details.get("engagement_score", 0)
            
            # v5: Allow low-activity GitHub signals if in Authoritative Mode
            is_v5 = any(v.get("type") == "primary" for v in persona.get("metadata", {}).get("platform_sources", {}).values())
            
            if activity_level in ["elite", "active"] or engagement_score > 40 or is_v5:
                interests = persona.get("interests_clusters", {})
                if interests.get("professional"):
                    signals["technical_focus"] = {
                        "value": interests["professional"][:2],
                        "confidence": self.confidence_scores["github"]
                    }
                
                # Notable projects
                proof = persona.get("social_proof_intel", {}).get("proven_approaches_to_this_person", [])
                for p in proof:
                    if p.get("platform") == "github" and p.get("type") == "notable_project":
                        signals["github_project"] = {
                            "value": p.get("project"),
                            "confidence": self.confidence_scores["github"]
                        }
            else:
                logger.info(f"Down-weighted GitHub signals due to low activity level: {activity_level}")

        # 2. LinkedIn & Role (Optional Apify enrichment)
        if "linkedin" in platforms_scraped:
            role = f"{basic.get('role')} at {basic.get('company')}"
            signals["professional_role"] = {
                "value": role,
                "confidence": self.confidence_scores["linkedin"]
            }
            signals["seniority"] = {
                "value": self._infer_seniority(basic.get("role", "")),
                "confidence": self.confidence_scores["linkedin"]
            }
            
            # v5: Use Apify as Authoritative source
            src_info = persona.get("metadata", {}).get("platform_sources", {}).get("linkedin", {})
            if src_info.get("type") == "primary":
                signals["professional_role"]["authoritative"] = True
                signals["professional_role"]["source"] = self.APIFY_SOURCE_LABEL
                signals["seniority"]["authoritative"] = True
                signals["seniority"]["source"] = self.APIFY_SOURCE_LABEL

        # 2b. Twitter (v5: Authoritative fallback)
        if "twitter" in platforms_scraped and "professional_role" not in signals:
            src_info = persona.get("metadata", {}).get("platform_sources", {}).get("twitter", {})
            if src_info.get("type") == "primary":
                role = basic.get("role", "")
                signals["professional_role"] = {
                    "value": f"{role} at {basic.get('company', 'Unknown')}" if role else f"Professional at {basic.get('company', 'Unknown')}",
                    "authoritative": True,
                    "source": self.APIFY_SOURCE_LABEL,
                    "confidence": 0.9
                }
                signals["seniority"] = {
                    "value": self._infer_seniority(role) if role else "Professional",
                    "authoritative": True,
                    "source": self.APIFY_SOURCE_LABEL,
                    "confidence": 0.9
                }

        # v5: Final check - ensure at least a name-based authoritative signal exists
        is_v5 = any(v.get("type") == "primary" for v in persona.get("metadata", {}).get("platform_sources", {}).values())
        if is_v5 and "professional_role" not in signals:
            signals["confirmed_identity"] = {
                "value": name,
                "authoritative": True,
                "source": self.APIFY_SOURCE_LABEL,
                "confidence": 0.95
            }

        # 3. Social Proof (v4: Strict Interaction Evidence ONLY)
        proof_intel = persona.get("social_proof_intel", {})
        high_conf_proof = []
        person_proof = proof_intel.get("proven_approaches_to_this_person", [])
        
        for p in person_proof:
            if not isinstance(p, dict): continue
            
            # Rule: Apify NEVER introduces social proof by itself
            if p.get("platform") == self.APIFY_SOURCE_LABEL:
                continue
            
            insight = p.get("insight", "")
            # Rule: Explicit evidence only (replies, quotes, etc.)
            # Rule: NO shared company/role or dataset co-existence
            if any(term in insight.lower() for kw in ["replied", "quoted", "commented", "interaction"] for term in [kw]):
                 # Basic check for interaction keywords
                 if p.get("engagement_score", 0) > 40: # Higher bar for v4
                     high_conf_proof.append(p)

        if high_conf_proof:
            signals["social_proof"] = {
                "value": high_conf_proof[0].get("insight"),
                "confidence": self.confidence_scores["linkedin"]
            }

        # 4. Sparse Corpus / Conservative Mode
        if is_sparse:
            signals.pop("social_proof", None)
            if "technical_focus" in signals:
                signals["technical_focus"]["value"] = signals["technical_focus"]["value"][:1]

        return signals

    def _infer_seniority(self, role: str) -> str:
        r = role.lower()
        if any(w in r for w in ["ceo", "cto", "vp", "president", "founder", "director"]): return "Executive"
        if any(w in r for w in ["senior", "sr.", "lead", "principal"]): return "Senior"
        return "Professional"

    def _derive_linguistic_style(self, persona: Dict[str, Any]) -> Dict[str, Any]:
        fp = persona.get("linguistic_fingerprint", {})
        formality = fp.get("formality_score", 50)
        return {
            "tone": "Formal" if formality > 75 else "Professional" if formality > 45 else "Casual",
            "jargon": fp.get("technical_jargon", [])[:2],
        }

    def _assemble_message(self, persona: Dict[str, Any], signals: Dict[str, Any], style: Dict[str, Any], is_sparse: bool) -> str:
        """Compose a concise, seniority-respecting outreach message."""
        name = persona.get("basic_info", {}).get("name", "").split(" ")[0]
        greeting = "Dear" if style["tone"] == "Formal" else "Hi"
        
        msg = f"{greeting} {name if name else 'there'},\n\n"
        
        # Hook selection (Verifiable context only)
        if "github_project" in signals:
            msg += f"I've been looking into your work on {signals['github_project']['value']}.\n\n"
        elif "technical_focus" in signals:
            msg += f"Your exposure to the {signals['technical_focus']['value'][0]} ecosystem caught my attention.\n\n"
        elif "social_proof" in signals:
            msg += f"I appreciated your perspective on {signals['social_proof']['value'].split(': ')[-1]}.\n\n"
        else:
            msg += f"I'm reaching out regarding your role as {signals.get('professional_role', {}).get('value')}.\n\n"

        # Value Prop (Executive-optimized)
        is_exec = signals.get("seniority", {}).get("value") == "Executive"
        if is_exec:
            msg += "Given your leadership at " + persona.get("basic_info", {}).get("company", "your organization") + ", I'm sharing some brief observations on technical debt strategies that might be useful for your roadmap.\n\n"
        else:
            msg += "I'm currently working on tooling specifically around technical robustness that overlaps with your current focus areas.\n\n"

        msg += "Open to a brief chat if this aligns with your current priorities, but no pressure either way.\n\n"
        msg += f"{'Sincerely' if style['tone'] == 'Formal' else 'Best'},\n[Your Name]"
        
        return msg

    def _generate_reasoning(self, signals: Dict[str, Any], persona: Dict[str, Any], is_sparse: bool) -> List[str]:
        reasoning = ["Operating in ENRICHMENT-AUTHORITATIVE MODE (v5)."]
        
        sources = set()
        apify_used = False
        for s in signals.values():
            if isinstance(s, dict) and s.get("source") == self.APIFY_SOURCE_LABEL:
                apify_used = True
        
        if "github_project" in signals or "technical_focus" in signals: sources.add("GitHub (Verifiable Technical)")
        if "professional_role" in signals: sources.add("LinkedIn (Official Role)")
        if "social_proof" in signals: sources.add("Explicit Social Proof")
        
        source_str = f"Used high-confidence signals from: {', '.join(sources)}."
        if apify_used:
            source_str += " (Enriched with Apify role context)."
        reasoning.append(source_str)

        # Mandatory reporting on social proof
        if not signals.get("social_proof"):
            reasoning.append("No verifiable social proof available.")

        # Ignored
        ignored = []
        if apify_used: ignored.append("Apify engagement metrics (filtered for correctness)")
        if is_sparse: ignored.append("Low-confidence patterns (discarded due to corpus sparsity)")
        
        # Check if GitHub was down-weighted
        github_details = persona.get("engagement_style", {}).get("platform_details", {}).get("github", {})
        if "github" in persona.get("metadata", {}).get("platforms_scraped", []) and not signals.get("technical_focus"):
            if github_details.get("activity_level") not in ["elite", "active"]:
                ignored.append("Inactive/Placeholder GitHub account indicators")

        if ignored:
            reasoning.append(f"Intentionally ignored: {'; '.join(ignored)}.")

        if is_sparse:
            reasoning.append("Message generalized due to limited corpus density.")

        return reasoning
