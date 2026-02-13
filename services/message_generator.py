"""
Message Generator — orchestrates prompt building + LLM generation
to produce multi-channel outreach messages from a PersonaProfile.

This is the top-level API for outreach generation.
No fallback to rule-based templates: if Ollama fails, errors surface.

Usage:
    from services.message_generator import generate_outreach_messages

    result = generate_outreach_messages(
        persona_profile=persona_v2,
        user_context={"your_name": "...", "pitch": "..."},
    )
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import Optional

from services.llm_service import (
    OllamaGenerationError,
    OllamaUnavailableError,
    get_llm_service,
)
from services.prompt_builder import CHANNEL_SPECS, PromptBuilder

logger = logging.getLogger("message_generator")


# ═════════════════════════════════════════════════════════════════════════════
# MESSAGE GENERATOR
# ═════════════════════════════════════════════════════════════════════════════

def generate_outreach_messages(
    persona_profile,
    user_context: dict,
    channels: list[str] | None = None,
    *,
    temperature: float = 0.7,
    max_tokens: int = 500,
) -> dict:
    """
    Generate personalized outreach messages for all channels.

    Args:
        persona_profile: PersonaProfile (Pydantic v2) or persona dict (v1).
        user_context: {your_name, your_company, your_role, pitch, cta}.
        channels: List of channels. Defaults to ["email", "linkedin", "whatsapp"].
        temperature: LLM sampling temperature.
        max_tokens: Max tokens per generation.

    Returns:
        {
            "success": True,
            "messages": {
                "email": {"subject": "...", "body": "...", "word_count": N},
                "linkedin": {"body": "...", "word_count": N},
                "whatsapp": {"body": "...", "word_count": N},
            },
            "metadata": {
                "model": "llama3:8b",
                "temperature": 0.7,
                "generated_at": "...",
                "persona_name": "...",
            },
        }

    Raises:
        OllamaUnavailableError: If Ollama is not running.
        OllamaGenerationError: If all generation attempts fail.
    """
    if channels is None:
        channels = ["email", "linkedin", "whatsapp"]

    # ── 1. Check LLM availability ────────────────────────────────────────
    llm = get_llm_service()
    health = llm.health_check(force=True)

    if not health["available"]:
        raise OllamaUnavailableError(
            f"Ollama is not available: {health['error']}\n"
            "Install Ollama from https://ollama.ai/download, then:\n"
            "  ollama serve\n"
            "  ollama pull llama3:8b"
        )

    logger.info(
        "LLM ready — model: %s, generating for %d channels",
        health["model"], len(channels),
    )

    # ── 2. Build prompts ─────────────────────────────────────────────────
    builder = PromptBuilder()
    prompts = builder.build_prompts(persona_profile, user_context, channels)

    # ── 3. Generate messages per channel ─────────────────────────────────
    messages = {}
    errors = {}

    for channel, prompt_data in prompts.items():
        try:
            logger.info("Generating %s message...", channel)

            raw_output = llm.generate(
                prompt=prompt_data["prompt"],
                system=prompt_data["system"],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            # Parse the output
            parsed = _parse_channel_output(channel, raw_output)
            messages[channel] = parsed

            logger.info(
                "  ✓ %s: %d words", channel, parsed["word_count"],
            )

        except (OllamaUnavailableError, OllamaGenerationError) as e:
            logger.error("  ✗ %s generation failed: %s", channel, e)
            errors[channel] = str(e)

    # ── 4. Build result ──────────────────────────────────────────────────
    if not messages:
        # All channels failed
        raise OllamaGenerationError(
            f"All channel generations failed:\n"
            + "\n".join(f"  {ch}: {err}" for ch, err in errors.items())
        )

    # Extract persona name for metadata
    persona_name = ""
    if hasattr(persona_profile, "name"):
        persona_name = persona_profile.name
    elif isinstance(persona_profile, dict):
        persona_name = (
            persona_profile.get("name", "")
            or persona_profile.get("basic_info", {}).get("name", "")
        )

    result = {
        "success": True,
        "messages": messages,
        "errors": errors if errors else None,
        "metadata": {
            "model": health["model"],
            "temperature": temperature,
            "generated_at": datetime.utcnow().isoformat(),
            "persona_name": persona_name,
            "channels_requested": channels,
            "channels_generated": list(messages.keys()),
        },
    }

    logger.info(
        "Generation complete — %d/%d channels successful",
        len(messages), len(channels),
    )
    return result


# ═════════════════════════════════════════════════════════════════════════════
# OUTPUT PARSING
# ═════════════════════════════════════════════════════════════════════════════

def _parse_channel_output(channel: str, raw_output: str) -> dict:
    """
    Parse LLM output into structured message data.

    Email: extracts Subject line + body.
    LinkedIn/WhatsApp: extracts body only.
    """
    text = raw_output.strip()

    if channel == "email":
        return _parse_email(text)
    else:
        return _parse_dm(text)


def _parse_email(text: str) -> dict:
    """Extract subject line and body from email output."""
    subject = ""
    body = text

    # Try to extract "Subject: ..." line
    subject_match = re.match(
        r"^(?:Subject|SUBJECT|subject)\s*:\s*(.+?)(?:\n|$)",
        text,
        re.IGNORECASE,
    )

    if subject_match:
        subject = subject_match.group(1).strip().strip('"').strip("'")
        # Body is everything after the subject line
        body = text[subject_match.end():].strip()
    else:
        # No explicit subject — use first sentence as subject
        first_line = text.split("\n")[0].strip()
        if len(first_line) < 80:
            subject = first_line
            body = "\n".join(text.split("\n")[1:]).strip()

    # Clean up body
    body = _clean_message_text(body)

    return {
        "subject": subject,
        "body": body,
        "word_count": len(body.split()),
    }


def _parse_dm(text: str) -> dict:
    """Parse a DM-style message (LinkedIn, WhatsApp)."""
    body = _clean_message_text(text)
    return {
        "body": body,
        "word_count": len(body.split()),
    }


def _clean_message_text(text: str) -> str:
    """Clean up LLM artifacts from generated text."""
    # Remove common LLM artifacts
    text = re.sub(r"^(Here'?s?|Below is|Here is).*?:\s*\n", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[.*?\]", "", text)  # Remove [placeholder] markers
    text = re.sub(r"\n{3,}", "\n\n", text)  # Collapse excessive newlines
    return text.strip()


# ═════════════════════════════════════════════════════════════════════════════
# DATABASE STORAGE
# ═════════════════════════════════════════════════════════════════════════════

def store_messages(messages_result: dict, persona_id: int | None = None):
    """
    Store generated messages in SQLite.

    Args:
        messages_result: Output from generate_outreach_messages().
        persona_id: Optional persona ID to link messages to.
    """
    try:
        import database as db
        model = messages_result.get("metadata", {}).get("model", "")
        temperature = messages_result.get("metadata", {}).get("temperature", 0.7)

        with db.get_db() as conn:
            for channel, msg in messages_result.get("messages", {}).items():
                conn.execute(
                    """INSERT INTO generated_messages
                       (persona_id, channel, subject, body, model, temperature, word_count)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        persona_id,
                        channel,
                        msg.get("subject", ""),
                        msg.get("body", ""),
                        model,
                        temperature,
                        msg.get("word_count", 0),
                    ),
                )

        logger.info("Stored %d messages in database", len(messages_result.get("messages", {})))

    except Exception as e:
        logger.error("Failed to store messages: %s", e)


# ═════════════════════════════════════════════════════════════════════════════
# CLI TEST
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import argparse
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(message)s")

    parser = argparse.ArgumentParser(description="Generate outreach messages from persona JSON")
    parser.add_argument("--persona", required=True, help="Path to persona JSON file (v1 or v2)")
    parser.add_argument("--name", default="Demo User", help="Your name")
    parser.add_argument("--company", default="", help="Your company")
    parser.add_argument("--pitch", default="", help="What you're offering")
    args = parser.parse_args()

    # Load persona
    with open(args.persona, "r", encoding="utf-8") as f:
        persona = json.load(f)

    user_context = {
        "your_name": args.name,
        "your_company": args.company,
        "pitch": args.pitch,
    }

    print(f"\n{'═' * 60}")
    print(f"  Generating outreach for: {persona.get('name', persona.get('basic_info', {}).get('name', '?'))}")
    print(f"{'═' * 60}\n")

    try:
        result = generate_outreach_messages(persona, user_context)

        for channel, msg in result["messages"].items():
            print(f"\n{'─' * 60}")
            print(f"  📨 {channel.upper()}")
            print(f"{'─' * 60}")
            if "subject" in msg:
                print(f"  Subject: {msg['subject']}")
                print()
            print(msg["body"])
            print(f"\n  [{msg['word_count']} words]")

        print(f"\n{'═' * 60}")
        print(f"  Model: {result['metadata']['model']}")
        print(f"{'═' * 60}\n")

    except (OllamaUnavailableError, OllamaGenerationError) as e:
        print(f"\n❌ Generation failed: {e}", file=sys.stderr)
        sys.exit(1)
