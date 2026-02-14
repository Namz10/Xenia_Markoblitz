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
from typing import Optional

logger = logging.getLogger("prompt_builder")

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
]

# ── Channel Constraints ─────────────────────────────────────────────────────

CHANNEL_SPECS = {
    "email": {
        "label": "Cold Email",
        "word_range": (60, 100),
        "structure": "Subject line (compelling, 6-10 words) + body with hook → value → CTA",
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
        "word_range": (40, 70),
        "structure": "Short hook → value prop → soft CTA. No subject line.",
        "format_instructions": (
            "Output ONLY the message body. No subject line, no greeting header.\n"
            "Start with a casual but specific hook referencing their work.\n"
            "Keep it conversational — this is a DM, not an email."
        ),
    },
    "whatsapp": {
        "label": "WhatsApp Message",
        "word_range": (30, 50),
        "structure": "Ultra-short. Direct value → CTA. Can use emojis if the persona does.",
        "format_instructions": (
            "Output ONLY the message body. Maximum 3 sentences.\n"
            "This is WhatsApp — be direct, concise, conversational.\n"
            "No formalities. Get straight to the point."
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

    def build_prompts(
        self,
        persona,  # PersonaProfile or dict
        user_context: dict,
        channels: list[str] | None = None,
    ) -> dict[str, dict]:
        """
        Build prompts for all requested channels.

        Args:
            persona: PersonaProfile (Pydantic) or persona dict (v1).
            user_context: {your_name, your_company, your_role, pitch, cta}.
            channels: List of channels. Defaults to all 3.

        Returns:
            {
                "email":    {"system": "...", "prompt": "..."},
                "linkedin": {"system": "...", "prompt": "..."},
                "whatsapp": {"system": "...", "prompt": "..."},
            }
        """
        if channels is None:
            channels = ["email", "linkedin", "whatsapp"]

        # Normalize persona to a portable accessor
        p = _PersonaAccessor(persona)

        prompts = {}
        for channel in channels:
            if channel not in CHANNEL_SPECS:
                logger.warning("Unknown channel '%s', skipping", channel)
                continue

            system_prompt = self._build_system_prompt(channel)
            user_prompt = self._build_user_prompt(p, user_context, channel)
            prompts[channel] = {
                "system": system_prompt,
                "prompt": user_prompt,
            }

        logger.info(
            "Built prompts for %d channels (persona: %s)",
            len(prompts), p.name or "Unknown",
        )
        return prompts

    # ── Layer 1: System Prompt ───────────────────────────────────────────

    def _build_system_prompt(self, channel: str) -> str:
        spec = CHANNEL_SPECS[channel]
        word_min, word_max = spec["word_range"]

        return (
            "You are the SENDER writing a short, natural outreach message "
            "to the recipient described below.\n\n"

            "CRITICAL IDENTITY RULES:\n"
            "- The persona profile describes the RECIPIENT.\n"
            "- The \"Current role\" is their latest position.\n"
            "- The \"Career history\" section lists past roles.\n"
            "- You may choose ONE role from career history if it better matches the pitch.\n"
            "- Never mention multiple roles in one message.\n"
            "- Never invent companies, roles, or projects.\n\n"

            "GROUNDING RULES:\n"
            "- Use ONLY information explicitly provided in the recipient profile.\n"
            "- Do NOT make assumptions about their role, expertise, or company.\n"
            "- Do NOT invent facts about what they work on.\n"
            "- If a field is missing, DO NOT guess.\n\n"

            "QUALITY RULES:\n"
            f"- Write a {spec['label']} between {word_min}-{word_max} words.\n"
            "- Sound like a real human, not an AI.\n"
            "- The FIRST sentence MUST mention:\n"
            "    • a role\n"
            "    • AND a company\n"
            "- This must come from either:\n"
            "    • Current role\n"
            "    • OR one experience from career history\n"
            "- Do NOT use vague phrases like:\n"
            "    'your work in', 'your interest in', 'your background in'\n"
            "- Always use concrete facts:\n"
            "    'Saw you're a Founding AI Engineer at SimpleTherapy'\n"
            "- Match the recipient's tone.\n"
            "- NEVER use these phrases: "
            f"{', '.join(repr(p) for p in BANNED_PHRASES[:8])}...\n\n"

            f"{spec['format_instructions']}"
        )

    # ── Layer 2-6: User Prompt ───────────────────────────────────────────

    def _build_user_prompt(
        self,
        p: _PersonaAccessor,
        user_context: dict,
        channel: str,
    ) -> str:
        sections = []

        # Layer 2: Persona Context
        sections.append(self._build_persona_context(p))

        # Layer 2b: Experience History
        sections.append(self._build_experience_layer(p))

        # Layer 3: Voice Fingerprint
        sections.append(self._build_voice_fingerprint(p, channel))

        # Layer 4: Channel-specific instructions
        sections.append(self._build_channel_instructions(channel, p))

        # Layer 5: User's offering
        sections.append(self._build_user_offering(user_context))

        # Layer 6: Anti-AI rules
        sections.append(self._build_anti_ai_rules(p))

        return "\n\n".join(s for s in sections if s)

    def _build_persona_context(self, p: _PersonaAccessor) -> str:
        lines = ["═══ RECIPIENT PROFILE ═══"]
        lines.append("⚠️ USE ONLY THE INFORMATION BELOW - DO NOT MAKE UP OR ASSUME ANYTHING ⚠️")
        lines.append("")

        if p.name:
            lines.append(f"Recipient name: {p.name}")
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

    def _build_experience_layer(self, p: _PersonaAccessor) -> str:
        experiences = p.experiences

        if not experiences:
            return ""

        lines = [
            "═══ VERIFIED CAREER HISTORY ═══",
            "You MUST choose ONE of these for the opening sentence.",
            "Do NOT invent roles or companies.",
            "",
        ]

        for i, exp in enumerate(experiences[:5], 1):
            role = exp.get("role", "")
            company = exp.get("company", "")
            if role and company:
                lines.append(f"{i}. {role} — {company}")
            elif role:
                lines.append(f"{i}. {role}")

        lines.append("")
        lines.append("RULE:")
        lines.append("The first sentence must start with:")
        lines.append("'Saw you're a {role} at {company}'")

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
            if formality is not None:
                if formality > 70:
                    lines.append("Tone: professional and respectful")
                else:
                    lines.append("Tone: conversational but professional")
            else:
                lines.append("Tone: professional and respectful")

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

        # Emoji guidance
        if channel == "email":
            lines.append("Emoji usage: None. Emails must not contain emojis.")
        else:
            emoji_style = p.emoji_style
            if emoji_style:
                if emoji_style.lower() in ("heavy", "moderate"):
                    lines.append(f"Emoji usage: {emoji_style}. Include 1-2 relevant emojis.")
                elif emoji_style.lower() == "light":
                    lines.append("Emoji usage: Light. Use at most 1 emoji, and only if natural.")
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
                "IMPORTANT: The recipient uses Hinglish (Hindi-English mix). "
                "Sprinkle in Hinglish to build rapport. Example: "
                "'bhai', 'yaar', 'achha', 'kya scene hai'."
            )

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

    def _build_user_offering(self, user_context: dict) -> str:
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
        if pitch:
            lines.append(f"What you're offering: {pitch}")
        
        # DYNAMIC CTA BASED ON PITCH CONTENT
        lines.append("\n═══ CALL TO ACTION (CTA) GUIDANCE ═══")
        if cta:
            lines.append(f"Use this specific CTA: {cta}")
        else:
            lines.append("Create a specific, low-friction CTA based on the pitch content:")
            lines.append("- If pitch mentions a technical problem → ask for 'quick feedback'")
            lines.append("- If pitch mentions data/results → offer to 'share findings'")
            lines.append("- If pitch mentions methodology → ask for 'technical review'")  
            lines.append("- If pitch mentions collaboration → suggest 'quick exchange'")
            lines.append("- Default: suggest 'quick async reply' (NOT 'call' unless necessary)")
            lines.append("\nAvoid generic 'let's schedule a 15-min call' — make it specific to the value prop")

        return "\n".join(lines)

    def _build_anti_ai_rules(self, p: _PersonaAccessor) -> str:
        lines = [
            "═══ CRITICAL WRITING RULES ═══",
            "- Jump straight into the hook (no 'Hi Name' greetings)",
            "- DO NOT use banned phrases: "
            + ", ".join(repr(b) for b in BANNED_PHRASES[:6]) + "...",
            "- Every sentence must add value. No filler.",
        ]
        
        # NEW: Technical depth requirements
        if p.jargon or p.interests:
            lines.append("\n═══ TECHNICAL DEPTH REQUIREMENTS ═══")
            lines.append("If your pitch mentions a technical problem or approach:")
            lines.append("- Show you understand WHY it's a problem (don't just name-drop it)")
            lines.append("- Mention what you've already tried (shows credibility)")
            lines.append("- Ask a specific technical question (not just 'thoughts?')")
            lines.append("Example: Instead of 'we hit GIL contention' → 'GIL contention at 120 FPS - already tried multiprocessing but IPC overhead kills us. Thoughts on nogil Python 3.13 vs Rust?'")
        
        # Seniority-specific rules
        seniority = p.seniority
        if seniority:
            lines.append("\n═══ SENIORITY-SPECIFIC TONE ═══")
            if seniority.lower() in ("executive", "c-level", "founder"):
                lines.append("- Senior professional: Be concise and peer-level (NOT sales-y)")
                lines.append("- Lead with impact/results, not process details")
                lines.append("- Tone should be colleague-to-colleague, not vendor-to-buyer")
            elif seniority.lower() == "professional":
                lines.append("- Mid-level professional: Balance technical depth with clarity")
                lines.append("- Show expertise but remain approachable")
            elif seniority.lower() in ("junior", "student"):
                lines.append("- Early-career: Be encouraging and offer genuine value")
                lines.append("- Focus on learning/growth, not hard sell")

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
