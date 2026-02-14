"""
Prompt Builder — converts PersonaProfile into multi-layer,
channel-specific prompts for LLM outreach generation.

Each prompt is built from 6 layers:
    1. System identity (static role + constraints)
    2. Persona context (dynamic from PersonaProfile)
    3. Voice fingerprint (formality, emoji, slang, Hinglish)
    4. Channel instructions (email / linkedin / whatsapp specifics)
    5. User offering (sender's pitch)
    6. Anti-AI rules (banned phrases, naturalness)
"""

from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from pipeline.schemas import PersonaProfile

logger = logging.getLogger("prompt_builder")

def select_hook_experience(pitch: str, experiences: list[dict], embed_fn) -> dict | None:
    """
    Selects the most relevant experience based on cosine similarity with the pitch,
    augmented with "Keyword Boost" logic for architectural precision.
    """
    if not experiences or not pitch or not embed_fn:
        return None

    try:
        # Keyword extraction for boosting
        stop_words = {"the", "and", "for", "with", "your", "this", "that", "from"}
        pitch_keywords = {
            w.strip(".,!?;:").lower() 
            for w in pitch.split() 
            if len(w) > 3 and w.lower() not in stop_words
        }

        # Embed pitch
        pitch_vec = embed_fn(pitch)
        if hasattr(pitch_vec, "tolist"):
             pitch_vec = pitch_vec.tolist()
        
        pitch_vec = np.array(pitch_vec)
        
        best_score = -1.0
        best_exp = None
        
        for exp in experiences:
            role = exp.get("role", "")
            company = exp.get("company", "")
            desc = exp.get("description", "")
            
            text = f"{role} at {company} {desc}".strip()
            if not text:
                continue
                
            exp_vec = embed_fn(text)
            if hasattr(exp_vec, "tolist"):
                exp_vec = exp_vec.tolist()
            
            exp_vec = np.array(exp_vec)
            
            # ── Semantic Weighting ──
            dot_product = np.dot(pitch_vec, exp_vec)
            norm_pitch = np.linalg.norm(pitch_vec)
            norm_exp = np.linalg.norm(exp_vec)
            
            if norm_pitch > 0 and norm_exp > 0:
                score = dot_product / (norm_pitch * norm_exp)
                
                # Apply Keyword Boost
                match_count = sum(1 for kw in pitch_keywords if kw in text.lower())
                if match_count > 0:
                    score *= (1.0 + (0.15 * min(match_count, 3)))
                
                if score > best_score:
                    best_score = score
                    best_exp = exp
                    
        return best_exp
    except Exception as e:
        logger.warning("Failed to select hook experience: %s", e)
        return None

def analyze_pitch_type(pitch: str) -> str:
    """
    Categorizes the pitch into a specific outreach type.
    """
    p = pitch.lower()
    if any(k in p for k in ["problem", "stuck", "issue", "unstable", "contention", "noise", "error"]):
        return "technical_problem"
    if any(k in p for k in ["approach", "methodology", "pipeline", "strategy", "architecture"]):
        return "methodology"
    if any(k in p for k in ["result", "data", "metric", "accuracy", "performance", "bench"]):
        return "data_results"
    if any(k in p for k in ["collaborate", "partner", "help", "build together", "exchange"]):
        return "collaboration"
    return "generic"

# ── Banned Phrases (Anti-AI Detection) ───────────────────────────────────────

BANNED_PHRASES = [
    "I hope this finds you well",
    "I hope this email finds you well",
    "I wanted to reach out",
    "I came across your profile",
    "exciting opportunity",
    "synergies",
    "circle back",
    "touch base",
    "leverage",
    "value proposition",
    "low-hanging fruit",
    "paradigm shift",
    "best-in-class",
    "game-changer",
    "revolutionary",
    "cutting-edge solution",
    "at the end of the day",
    "move the needle",
    "deep dive",
    "thought leader",
    "disruptive",
    "innovative solution",
    "caught my attention",
    "reaching out because",
    "your work caught",
]

HINGLISH_PHRASES = {
    "openers": ["yaar", "bhai", "boss"],
    "intensifiers": ["kaafi", "bahut"],
    "problems": ["issue aa raha hai", "thoda unstable"],
    "questions": ["koi idea?", "kya scene hai?"],
    "actions": ["try kiya", "dekha"],
}

CTA_TEMPLATES = {
    'technical_problem': [
        "Have you seen this in {domain}?",
        "Any ideas on what we're missing?",
        "Worth trying {alternative_approach}?",
    ],
    'methodology': [
        "Curious how you'd approach {specific_aspect}?",
        "Does this match what you've seen work?",
    ],
    'data_results': [
        "How do these metrics compare to your {specific_metric}?",
        "Seen better results with {alternative_method}?",
    ],
    'collaboration': [
        "Would love to show you {feature} if you're curious.",
        "Could we exchange notes on {specific_topic}?",
    ],
    'generic': [
        "Curious for your take on {topic}.",
        "Ever run into this with {technology}?",
    ]
}

# ── Channel Constraints ─────────────────────────────────────────────────────

CHANNEL_SPECS = {
    "email": {
        "label": "Cold Email",
        "word_range": (60, 90),
        "structure": "Subject line (compelling, 6-10 words) + body with 2-3 short paragraphs (hook → value → CTA)",
        "format_instructions": (
            "Output EXACTLY in this format:\n"
            "Subject: [your subject line here]\n\n"
            "[body of the email]\n\n"
            "Do NOT include greetings like 'Dear' or sign-offs like 'Best regards'. "
            "Start with a hook that references something specific about the recipient."
        ),
    },
    "linkedin": {
        "label": "LinkedIn DM",
        "word_range": (40, 65),
        "structure": "Short hook → value prop → soft CTA. No subject line.",
        "format_instructions": (
            "Output ONLY the message body. No subject line, no greeting header.\n"
            "Keep it conversational — this is a DM, not an email."
        ),
    },
    "whatsapp": {
        "label": "WhatsApp Message",
        "word_range": (25, 45),
        "structure": "3-4 SHORT lines (bubbles). Greeting/hook → technical context → question CTA.",
        "format_instructions": (
            "Output ONLY the message body.\n"
            "This is WhatsApp — split the content into 3-4 separate chunks using double newlines (\\n\\n) to simulate separate message bubbles.\n"
            "Total Maximum 4 short lines.\n"
            "Be direct, concise, and conversational. No email-style block text."
        ),
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# PROMPT BUILDER
# ═════════════════════════════════════════════════════════════════════════════

class PromptBuilder:
    """
    Converts a PersonaProfile + user context into channel-specific prompts.

    Works with the v2 PersonaProfile (Pydantic model from pipeline.schemas).
    Also handles v1 persona dicts with graceful key lookups.
    """

    def __init__(self):
        self._embedder = None

    @property
    def embedding_fn(self):
        """Lazy-load the embedder from the pipeline's vector store logic."""
        if self._embedder is None:
            try:
                from pipeline.vector_store import _get_embedder
                self._embedder = _get_embedder().encode
            except Exception as e:
                logger.warning("Could not load embedding model for hook selection: %s", e)
                # Fallback to a dummy function that returns zeros if model fails
                self._embedder = lambda x: np.zeros(384) 
        return self._embedder

    def build_prompts(
        self,
        persona,  # PersonaProfile or dict
        user_context: dict,
        channels: list[str] | None = None,
    ) -> dict[str, dict]:
        """
        Build prompts for all requested channels.
        """
        if channels is None:
            channels = ["email", "linkedin", "whatsapp"]

        # Normalize persona to a portable accessor
        p = _PersonaAccessor(persona)

        # ── Pitch Analysis (New for v2) ──
        pitch = user_context.get("pitch", "")
        pitch_type = analyze_pitch_type(pitch)
        user_context["_pitch_type"] = pitch_type

        # ── HYBRID ROLE SELECTION ──
        # Find best-matching experience for the pitch
        hook_exp = select_hook_experience(
            pitch=pitch,
            experiences=p.experiences,
            embed_fn=self.embedding_fn
        )

        selected_hook = None
        if hook_exp and hook_exp.get("role"):
            selected_hook = f"{hook_exp['role']} at {hook_exp['company']}" if hook_exp.get("company") else hook_exp['role']

        prompts = {}
        for channel in channels:
            if channel not in CHANNEL_SPECS:
                logger.warning("Unknown channel '%s', skipping", channel)
                continue

            system_prompt = self._build_system_prompt(channel, pitch_type)
            user_prompt = self._build_user_prompt(p, user_context, channel, selected_hook, pitch_type)
            prompts[channel] = {
                "system": system_prompt,
                "prompt": user_prompt,
            }

        logger.info(
            "Built prompts for %d channels (persona: %s) | Type: %s",
            len(prompts), p.name or "Unknown", pitch_type
        )
        return prompts

    # ── Layer 1: System Prompt ───────────────────────────────────────────

    def _build_system_prompt(self, channel: str, pitch_type: str = "generic") -> str:
        spec = CHANNEL_SPECS[channel]
        word_min, word_max = spec["word_range"]

        return (
            f"You are a Senior AI Engineer writing a {spec['label']} outreach message.\n"
            "Your identity: You are a peer professional, not a salesperson.\n\n"
            
            "STRICT LENGTH ENFORCEMENT:\n"
            f"- Your message MUST be between {word_min} and {word_max} words.\n"
            "- Count your words carefully.\n"
            f"- If you write >{word_max} words, CUT the least essential sentence.\n\n"

            "IDENTITY RULES:\n"
            "- The persona profile describes the RECIPIENT.\n"
            "- The \"Current role\" is their latest position.\n"
            "- The \"Primary relevant experience\" is the best match to the pitch.\n"
            "- Use ONLY ONE role in the opening line.\n"
            "- Prefer the primary relevant experience if provided.\n"
            "- Otherwise use the current role.\n"
            "- Never mention multiple roles in one message.\n"
            "- Never invent companies, roles, or projects.\n\n"

            "OPENING SENTENCE REQUIREMENTS:\n"
            "✓ Must mention exactly ONE role and ONE company from the profile.\n"
            "✓ May optionally include recipient's first name.\n"
            "✓ Must sound natural, not templated.\n"
            "✗ Do NOT use vague phrases like 'your work in' or 'your background in'.\n"
            "✓ Good: 'Saw you're a Research Intern at MIT'.\n"
            "✓ Good: 'Arnav, your role as Research Intern at MIT caught my eye'.\n\n"

            "GROUNDING RULES:\n"
            "- Use ONLY information explicitly provided in the recipient profile.\n"
            "- Do NOT make assumptions about their role, expertise, or company.\n"
            "- Do NOT invent facts about what they work on.\n"
            "- If a field is missing, DO NOT guess.\n\n"

            "QUALITY RULES:\n"
            f"- Sound like a real human, not an AI.\n"
            "- Match the recipient's tone.\n"
            "- Avoid rigid templates or repeated sentence patterns.\n"
            "- Vary the opening phrasing while keeping role + company grounded.\n"
            "- NEVER use these phrases: "
            f"{', '.join(repr(p) for p in BANNED_PHRASES[:8])}...\n\n"

            "EMAIL STRUCTURE RULES (Applies only to Email):\n"
            "- Email must have 2–3 short paragraphs.\n"
            "- Paragraph 1: Hook + why you’re reaching out.\n"
            "- Paragraph 2: Specific technical context or value.\n"
            "- Final line: Clear, low-friction CTA.\n"
            "- Do NOT write it as a single block like a chat message.\n\n"

            f"{spec['format_instructions']}"
        )

    # ── Layer 2-6: User Prompt ───────────────────────────────────────────

    def _build_user_prompt(
        self,
        p: _PersonaAccessor,
        user_context: dict,
        channel: str,
        selected_hook: str | None = None,
        pitch_type: str = "generic"
    ) -> str:
        sections = []

        # Layer 2: Persona Context
        sections.append(self._build_persona_context(p))

        # Layer 2b: Experience History
        sections.append(self._build_experience_layer(p, selected_hook))

        # Layer 3: Voice Fingerprint
        sections.append(self._build_voice_fingerprint(p, channel))

        # Layer 4: Channel-specific instructions
        sections.append(self._build_channel_instructions(channel, p))

        # Layer 5: User's offering
        sections.append(self._build_user_offering(user_context, pitch_type))

        # Layer 6: Anti-AI rules
        sections.append(self._build_anti_ai_rules(p, pitch_type))

        return "\n\n".join(s for s in sections if s)

    def _build_persona_context(self, p: _PersonaAccessor) -> str:
        lines = ["═══ RECIPIENT PROFILE ═══"]
        lines.append("⚠️ USE ONLY THE INFORMATION BELOW - DO NOT MAKE UP OR ASSUME ANYTHING ⚠️")
        lines.append("")

        if p.name:
            lines.append(f"Recipient full name: {p.name}")
            lines.append(f"Recipient first name: {p.first_name}")
            lines.append("Use first name naturally if the channel allows it.")
        if p.role:
            lines.append(f"Current official role (latest): {p.role}")
        else:
            lines.append("Current role: UNKNOWN - do not guess")
        
        if p.company:
            lines.append(f"Company: {p.company}")
        else:
            lines.append("Company: UNKNOWN - do not guess")
        
        if p.seniority:
            lines.append(f"Seniority level: {p.seniority}")
        if p.industry:
            lines.append(f"Industry: {p.industry}")
        if p.location:
            lines.append(f"Location: {p.location}")

        # Interests
        interests = p.interests
        if interests:
            lines.append(f"\nProfessional interests (VERIFIED): {', '.join(interests[:8])}")
            lines.append("^^ Only reference these interests - nothing else")

        # Technical jargon
        jargon = p.jargon
        if jargon:
            lines.append(f"\nTechnical expertise (VERIFIED): {', '.join(jargon[:8])}")
            lines.append("^^ Only reference this expertise - do not invent new areas")

        # Outreach hooks — the gold
        hooks = p.outreach_hooks
        if hooks:
            lines.append("\n═══ SECONDARY HOOKS (optional) ═══")
            lines.append("Use only if role-based hook is not available.")
            for i, hook in enumerate(hooks[:3], 1):
                lines.append(f"{i}. {hook}")
            lines.append("\nThese hooks are secondary - prioritize role+company openings")
        else:
            lines.append("\n⚠️ No pre-built hooks available")
            lines.append("Reference their role + company generically, DO NOT make up specific projects")

        return "\n".join(lines)

    def _build_experience_layer(self, p: _PersonaAccessor, selected_hook: str | None = None) -> str:
        experiences = p.experiences

        if not experiences:
            return ""

        lines = ["═══ VERIFIED CAREER HISTORY ═══"]
        
        if selected_hook:
            lines.append("\n═══ PRIMARY RELEVANT EXPERIENCE (use this if suitable) ═══")
            lines.append(selected_hook)
            lines.append("")

        lines.extend([
            "Full Career History:",
            "You MUST choose ONE of these for the opening sentence.",
            "Do NOT invent roles or companies.",
            "",
        ])

        for i, exp in enumerate(experiences[:5], 1):
            role = exp.get("role", "")
            company = exp.get("company", "")
            if role and company:
                lines.append(f"{i}. {role} — {company}")
            elif role:
                lines.append(f"{i}. {role}")

        lines.append("")
        lines.append("RULE:")
        lines.append("The first sentence MUST:")
        lines.append("- Mention exactly one role and one company from the profile.")
        lines.append("- Optionally include the recipient’s first name.")
        lines.append("- Sound natural, not templated.")
        
        lines.append("\nFor WhatsApp:")
        lines.append("- The first line must mention one role and one company.")
        lines.append("- It may include the recipient’s first name.")
        lines.append("- It should sound like a natural message, not a formal hook.")

        return "\n".join(lines)

    def _build_voice_fingerprint(self, p: _PersonaAccessor, channel: str) -> str:
        """
        Builds voice fingerprint rules. Channel-dependent mirroring:
        - Email: formal override
        - LinkedIn: light mirroring
        - WhatsApp: full mirroring
        """
        lines = ["═══ VOICE FINGERPRINT (mirror this style) ═══"]

        if channel == "email":
            tone_mode = "formal"
        elif channel == "linkedin":
            tone_mode = "balanced"
        elif channel == "whatsapp":
            if p.hinglish_detected:
                tone_mode = "casual_hinglish"
            else:
                tone_mode = "mirror"
        else:
            tone_mode = "mirror"

        formality = p.formality_score

        if tone_mode == "formal":
            lines.append("Tone: PROFESSIONAL EMAIL STYLE")
            lines.append("- Always use clear, professional language")
            lines.append("- No slang, no Hinglish, no emojis")
            lines.append("- Even if the recipient is casual elsewhere, keep email professional")

        elif tone_mode == "balanced":
            lines.append("Tone: conversational professional")
            lines.append("- Write like a short DM between engineers")
            lines.append("- Natural, direct, slightly informal")
            lines.append("- No corporate phrasing or sales tone")
            lines.append("- Can use contractions (we're, you've)")

        elif tone_mode == "casual_hinglish":
            lines.append("Tone: CASUAL Hinglish chat style")
            lines.append("- Sound like two engineers texting")
            lines.append("- Short, natural sentences")
            lines.append("- Slightly informal wording is good")
            lines.append("- Do NOT sound like an email or LinkedIn message")
            lines.append("- Use light Hinglish naturally in the message")

        elif tone_mode == "mirror":
            if formality is not None:
                if formality > 70:
                    lines.append("Tone: FORMAL and professional")
                    lines.append("- Use complete sentences and proper grammar")
                    lines.append("- Write like a peer professional, not a salesperson")
                elif formality > 45:
                    lines.append("Tone: BALANCED — professional but approachable")
                    lines.append("- Conversational where appropriate, but maintain professionalism")
                    lines.append("- Can use contractions (we're, you've)")
                else:
                    lines.append("Tone: CASUAL and direct")
                    lines.append("- Short sentences, informal language")
                    lines.append("- Can drop articles (the, a) for brevity")
            
            if channel == "whatsapp":
                lines.append("STYLE RULE:")
                lines.append("- Sound like a real person texting, not emailing")
                lines.append("- Short sentences")
                lines.append("- Slightly informal is good")
                lines.append("- Avoid corporate or academic phrasing")
                lines.append("- Break the message into 2–3 short lines.")
                lines.append("- Use double newlines (\\n\\n) to simulate separate message bubbles.")
                lines.append("- At least one sentence should sound conversational, not technical.")
                lines.append("- Avoid long academic or email-style sentences.")
                lines.append("- At least one sentence must sound like spoken conversation.")
                lines.append("  Example tone: 'yaar issue aa raha hai', 'koi idea?', 'thoda unstable lag raha hai'.")

        # Emoji guidance
        if channel == "email":
            lines.append("Emoji usage: None. Emails must contain ZERO emojis.")
        else:
            emoji_style = p.emoji_style
            if emoji_style:
                count_rule = "1-2" if emoji_style.lower() in ("heavy", "moderate") else "at most 1"
                lines.append(f"Emoji usage: {emoji_style}. Use {count_rule} relevant emojis.")
                lines.append("- Placement: Prefer placing emojis at the end of sentences for natural flow.")
                lines.append("- Do NOT over-index on emojis; they should enhance, not distract.")
            else:
                lines.append("Emoji usage: None. Do NOT use emojis.")

        # Slang guidance (Only if not email)
        if tone_mode != "formal":
            slang_style = p.slang_style
            if slang_style and slang_style.lower() in ("heavy", "moderate"):
                lines.append(
                    f"Slang: The recipient uses slang ({slang_style}). "
                    "You may use light informal language."
                )

        # Hinglish (WhatsApp only)
        if channel == "whatsapp" and p.hinglish_detected:
            lines.append(
                "\n═══ LINGUISTIC MAPPING (Hinglish Mode) ═══"
            )
            lines.append("IMPORTANT: The recipient uses Hinglish (Hindi-English mix).")
            lines.append("You MUST include 1–2 short Hinglish phrases from the bank below.")
            
            lines.append("\nHinglish Phrase Bank (Use naturally):")
            for cat, phrases in HINGLISH_PHRASES.items():
                lines.append(f"- {cat.capitalize()}: {', '.join(phrases)}")
            
            lines.append("\nLinguistic Mapping Examples:")
            lines.append("- Instead of 'I tried', use 'Try kiya'")
            lines.append("- Instead of 'Did it happen?', use 'Kya scene hai?'")
            lines.append("- Instead of 'Friend/Colleague', use 'yaar' or 'bhai'")
            lines.append("- Instead of 'Very/Quite', use 'kaafi' or 'thoda'")
            lines.append("- Instead of 'I think/It seems', use 'lagta hai'")
            
            lines.append("\nCRITICAL: At least ONE Hinglish phrase must be in technical/problem context.")
            lines.append("Example: 'BiLSTM kaafi unstable ho raha hai'.")
            lines.append("Do NOT overuse. Keep it mixed and natural.")

        # Tone mirroring guide (pre-built by persona synthesizer)
        tone_guide = p.tone_guide
        if tone_guide and tone_mode == "mirror":
            lines.append(f"\nTone guide: {tone_guide}")

        return "\n".join(lines)

    def _build_channel_instructions(self, channel: str, p: _PersonaAccessor) -> str:
        spec = CHANNEL_SPECS[channel]
        word_min, word_max = spec["word_range"]

        # Check persona's preferred tone for this channel
        channel_tones = p.channel_tones
        preferred_tone = channel_tones.get(channel, "")

        lines = [f"═══ CHANNEL: {spec['label'].upper()} ═══"]
        lines.append(f"Structure: {spec['structure']}")
        lines.append(f"Target length: {word_min}-{word_max} words (STRICT)")

        if preferred_tone:
            lines.append(f"Preferred tone for this channel: {preferred_tone}")

        return "\n".join(lines)

    def _build_user_offering(self, user_context: dict, pitch_type: str = "generic") -> str:
        lines = ["═══ YOUR OFFERING (what you're pitching) ═══"]

        your_name = user_context.get("your_name", "")
        your_company = user_context.get("your_company", "")
        your_role = user_context.get("your_role", "")
        pitch = user_context.get("pitch", "")
        cta = user_context.get("cta", "")

        if your_name:
            lines.append(f"Your name: {your_name}")
        if your_company:
            lines.append(f"Your company: {your_company}")
        if your_role:
            lines.append(f"Your role: {your_role}")
        
        lines.append(f"\nYour Core Pitch:\n{pitch}")
        
        # ── Dynamic CTA Templates (New for v2) ──
        templates = CTA_TEMPLATES.get(pitch_type, CTA_TEMPLATES["generic"])
        lines.append("\n═══ CALL TO ACTION (CTA) GUIDANCE ═══")
        if cta:
            lines.append(f"Target CTA: {cta}")
        
        lines.append("\nRECOMMENDED CTA TEMPLATES (adapt these based on pitch content):")
        for t in templates:
            lines.append(f"- {t}")
        
        lines.append("\nBANNED generic CTAs:")
        lines.append("✗ NEVER use: 'thoughts?', 'let's chat', 'schedule a call'")
        lines.append("✓ ALWAYS be specific to the problem/value mentioned.")

        return "\n".join(lines)

    def _build_anti_ai_rules(self, p: _PersonaAccessor, pitch_type: str = "generic") -> str:
        lines = [
            "═══ CRITICAL WRITING RULES ═══",
            "- You may use the recipient’s first name naturally in the first sentence.",
            "- Do NOT use formal greetings like \"Dear\" or \"Respected\".",
            "- DO NOT use banned phrases: "
            + ", ".join(repr(b) for b in BANNED_PHRASES[:6]) + "...",
            "- Every sentence must add value. No filler.",
        ]

        # Seniority specific tone
        seniority = p.seniority.lower()
        if any(s in seniority for s in ["intern", "student", "junior"]):
            lines.append("- EARLY-CAREER: Be encouraging and offer genuine value.")
            lines.append("- Focus on learning/growth, not a hard sell.")
            lines.append("- Offer to share knowledge/resources.")
        elif any(s in seniority for s in ["senior", "lead", "staff", "head", "director", "vp", "chief"]):
            lines.append("- SENIOR PROFESSIONAL: Be concise and peer-level.")
            lines.append("- Lead with impact/results, not process details.")
            lines.append("- Tone: colleague-to-colleague, NOT vendor-to-buyer.")

        # Technical Depth Enforcement
        lines.append("\n═══ TECHNICAL DEPTH ENFORCEMENT ═══")
        if pitch_type == "technical_problem":
            lines.append("Since this is a technical problem pitch:")
            lines.append("1. Explain WHY it's a problem.")
            lines.append("2. Show what you've ALREADY TRIED.")
            lines.append("3. Ask a SPECIFIC technical question.")
            lines.append("\nGOOD EXAMPLE: 'GIL contention at 120 FPS—already tried multiprocessing but IPC overhead kills us. Thoughts on nogil Python 3.13 vs Rust?'")
            lines.append("BAD EXAMPLE: 'We're having GIL contention issues. Any thoughts?'")
        else:
            lines.append("- Avoid generic praise. Be specific about the technology/methodology.")
            lines.append("- If mentioning a problem, show you understand the technical trade-offs.")

        # WhatsApp Bubble Logic
        lines.append("\nWHATSAPP STRUCTURE CHECKLIST (Internal):")
        lines.append("✓ Message is broken into 3-4 SHORT lines (not a paragraph)")
        lines.append("✓ At least ONE line sounds conversational, not technical")
        lines.append("✓ Ends with a direct question")
        lines.append("✓ Reads like a text message, NOT an email")

        return "\n".join(lines)


# ═════════════════════════════════════════════════════════════════════════════
# PERSONA ACCESSOR — normalizes v1 dict / v2 Pydantic access
# ═════════════════════════════════════════════════════════════════════════════

class _PersonaAccessor:
    """
    Uniform accessor for PersonaProfile (Pydantic v2) or legacy persona dict (v1).
    Never raises on missing fields — returns sensible defaults.
    """

    def __init__(self, persona):
        self._is_pydantic = hasattr(persona, "model_dump")
        if self._is_pydantic:
            self._d = persona.model_dump(mode="json")
            self._obj = persona
        elif isinstance(persona, dict):
            self._d = persona
            self._obj = None
        else:
            self._d = {}
            self._obj = None

    def _get(self, *keys, default=None):
        """Traverse nested keys."""
        val = self._d
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
            if val is None:
                return default
        return val

    @property
    def name(self) -> str:
        return (
            self._get("name")
            or self._get("basic_info", "name")
            or ""
        )

    @property
    def first_name(self) -> str:
        full = self.name.strip()
        if not full:
            return ""
        return full.split()[0]

    @property
    def role(self) -> str:
        return (
            self._get("role")
            or self._get("basic_info", "role")
            or ""
        )

    @property
    def company(self) -> str:
        return (
            self._get("company")
            or self._get("basic_info", "company")
            or ""
        )

    @property
    def seniority(self) -> str:
        return self._get("seniority") or ""

    @property
    def industry(self) -> str:
        return self._get("industry") or ""

    @property
    def location(self) -> str:
        return (
            self._get("location")
            or self._get("basic_info", "location")
            or ""
        )

    @property
    def formality_score(self) -> float | None:
        return (
            self._get("communication", "formality_score")
            or self._get("linguistic_fingerprint", "formality_score")
        )

    @property
    def emoji_style(self) -> str:
        return (
            self._get("communication", "emoji_style")
            or ""
        )

    @property
    def slang_style(self) -> str:
        return (
            self._get("communication", "slang_style")
            or ""
        )

    @property
    def hinglish_detected(self) -> bool:
        return bool(
            self._get("communication", "hinglish_detected")
            or self._get("linguistic_analysis", "hinglish_indicators", "detected")
        )

    @property
    def tone_guide(self) -> str:
        return self._get("tone_mirroring_guide") or ""

    @property
    def outreach_hooks(self) -> list[str]:
        return self._get("outreach_hooks") or []

    @property
    def interests(self) -> list[str]:
        prof = self._get("professional_interests") or []
        if not prof:
            # v1 fallback
            clusters = self._get("interests_clusters", "professional") or []
            prof = clusters
        return prof

    @property
    def jargon(self) -> list[str]:
        return (
            self._get("technical_jargon")
            or self._get("linguistic_fingerprint", "technical_jargon")
            or []
        )

    @property
    def channel_tones(self) -> dict:
        return self._get("communication", "preferred_channel_tones") or {}

    @property
    def experiences(self) -> list[dict]:
        return self._get("experience_summary") or []
