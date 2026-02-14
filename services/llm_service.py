"""
Ollama LLM Service — HTTP wrapper for local Ollama inference.

Handles model detection, health checks, generation with retry logic,
and graceful error reporting when Ollama is unavailable.

Usage:
    from services.llm_service import get_llm_service

    llm = get_llm_service()
    health = llm.health_check()
    if health["available"]:
        text = llm.generate("Write a cold email...")
"""

from __future__ import annotations

import json
import logging
import time
from typing import Optional

import requests

logger = logging.getLogger("llm_service")

# ── Configuration ────────────────────────────────────────────────────────────

OLLAMA_BASE_URL = "http://localhost:11434"

# Model fallback chain — try in order, use first available
MODEL_PRIORITY = [
    "llama3:8b",
    "llama3.1:8b",
    "llama3:latest",
    "mistral:7b",
    "mistral:latest",
    "phi3:mini",
    "qwen2.5:1.5b",
    "llama3.2:1b",
]

DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 500
DEFAULT_TIMEOUT = 60  # seconds
HEALTH_CHECK_TIMEOUT = 5  # seconds


# ═════════════════════════════════════════════════════════════════════════════
# OLLAMA SERVICE
# ═════════════════════════════════════════════════════════════════════════════

class OllamaService:
    """
    Wrapper around the Ollama REST API.

    Provides health checking, model auto-detection, and text generation
    with retry logic. Surfaces errors clearly — no silent fallbacks.
    """

    def __init__(self, base_url: str = OLLAMA_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self._active_model: Optional[str] = None
        self._available_models: list[str] = []
        self._last_health_check: float = 0
        self._health_cache_ttl: float = 30  # re-check every 30s

    # ── Health Check ─────────────────────────────────────────────────────

    def health_check(self, force: bool = False) -> dict:
        """
        Check if Ollama is running and which models are available.

        Returns:
            {
                "available": bool,
                "model": str or None,       # best available model
                "models": ["llama3:8b", ...],
                "error": str or None
            }
        """
        now = time.time()
        if not force and (now - self._last_health_check) < self._health_cache_ttl:
            return {
                "available": self._active_model is not None,
                "model": self._active_model,
                "models": self._available_models,
                "error": None if self._active_model else "No model selected",
            }

        try:
            resp = requests.get(
                f"{self.base_url}/api/tags",
                timeout=HEALTH_CHECK_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()

            # Extract model names from Ollama's response
            installed_models = []
            for model_info in data.get("models", []):
                name = model_info.get("name", "")
                if name:
                    installed_models.append(name)

            self._available_models = installed_models
            self._last_health_check = now

            # Pick best model from priority chain
            self._active_model = self._select_best_model(installed_models)

            if not self._active_model and installed_models:
                # No preferred model found, but some model exists — use first
                self._active_model = installed_models[0]
                logger.info("Using non-preferred model: %s", self._active_model)

            if not self._active_model:
                return {
                    "available": False,
                    "model": None,
                    "models": installed_models,
                    "error": "Ollama is running but no models installed. Run: ollama pull llama3:8b",
                }

            logger.info(
                "Ollama healthy — model: %s (%d models available)",
                self._active_model, len(installed_models),
            )
            return {
                "available": True,
                "model": self._active_model,
                "models": installed_models,
                "error": None,
            }

        except requests.ConnectionError:
            self._active_model = None
            self._available_models = []
            self._last_health_check = now
            error_msg = (
                "Ollama is not running. "
                "Install from https://ollama.ai/download then run: "
                "ollama serve && ollama pull llama3:8b"
            )
            logger.warning(error_msg)
            return {
                "available": False,
                "model": None,
                "models": [],
                "error": error_msg,
            }

        except Exception as e:
            self._active_model = None
            self._available_models = []
            self._last_health_check = now
            logger.error("Ollama health check failed: %s", e)
            return {
                "available": False,
                "model": None,
                "models": [],
                "error": str(e),
            }

    def is_available(self) -> bool:
        """Quick availability check (uses cached result if fresh)."""
        return self.health_check()["available"]

    # ── Generation ───────────────────────────────────────────────────────

    def generate(
        self,
        prompt: str,
        *,
        system: str = "",
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        timeout: int = DEFAULT_TIMEOUT,
        retries: int = 1,
    ) -> str:
        """
        Generate text using Ollama.

        Args:
            prompt: The user prompt.
            system: Optional system prompt.
            temperature: Sampling temperature (0.0-1.0).
            max_tokens: Maximum tokens to generate.
            timeout: Request timeout in seconds.
            retries: Number of retry attempts on failure.

        Returns:
            Generated text string.

        Raises:
            OllamaUnavailableError: If Ollama is not running.
            OllamaGenerationError: If generation fails after retries.
        """
        # Ensure we have a model
        if not self._active_model:
            health = self.health_check(force=True)
            if not health["available"]:
                raise OllamaUnavailableError(health["error"])

        payload = {
            "model": self._active_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if system:
            payload["system"] = system

        last_error = None
        for attempt in range(1, retries + 2):  # retries + 1 initial attempt
            try:
                logger.debug(
                    "Generating (attempt %d/%d, model=%s, temp=%.1f)...",
                    attempt, retries + 1, self._active_model, temperature,
                )

                resp = requests.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=timeout,
                )
                resp.raise_for_status()
                data = resp.json()

                generated_text = data.get("response", "").strip()
                if not generated_text:
                    raise OllamaGenerationError("Ollama returned empty response")

                # Log stats
                eval_count = data.get("eval_count", 0)
                total_duration = data.get("total_duration", 0)
                duration_s = total_duration / 1e9 if total_duration else 0
                logger.info(
                    "Generated %d tokens in %.1fs (model=%s)",
                    eval_count, duration_s, self._active_model,
                )

                return generated_text

            except requests.ConnectionError:
                last_error = OllamaUnavailableError(
                    "Lost connection to Ollama during generation. Is it still running?"
                )
                logger.warning("Connection lost (attempt %d/%d)", attempt, retries + 1)

            except requests.Timeout:
                last_error = OllamaGenerationError(
                    f"Ollama timed out after {timeout}s. "
                    "Try a smaller model or increase timeout."
                )
                logger.warning("Timeout (attempt %d/%d)", attempt, retries + 1)

            except requests.HTTPError as e:
                last_error = OllamaGenerationError(f"Ollama HTTP error: {e}")
                logger.warning("HTTP error (attempt %d/%d): %s", attempt, retries + 1, e)

            except Exception as e:
                last_error = OllamaGenerationError(f"Unexpected error: {e}")
                logger.warning("Error (attempt %d/%d): %s", attempt, retries + 1, e)

            # Brief pause before retry
            if attempt <= retries:
                time.sleep(1)

        # All attempts failed
        raise last_error

    # ── Helpers ───────────────────────────────────────────────────────────

    def _select_best_model(self, installed: list[str]) -> Optional[str]:
        """Pick the highest-priority model that is installed."""
        installed_lower = {m.lower(): m for m in installed}
        for preferred in MODEL_PRIORITY:
            if preferred.lower() in installed_lower:
                return installed_lower[preferred.lower()]
            # Also check without tag (e.g., "llama3" matches "llama3:latest")
            base_name = preferred.split(":")[0]
            for inst_name in installed_lower:
                if inst_name.startswith(base_name):
                    return installed_lower[inst_name]
        return None

    def get_model_info(self) -> dict:
        """Return info about the currently active model."""
        return {
            "model": self._active_model,
            "available_models": self._available_models,
            "base_url": self.base_url,
        }


# ═════════════════════════════════════════════════════════════════════════════
# CUSTOM EXCEPTIONS
# ═════════════════════════════════════════════════════════════════════════════

class OllamaUnavailableError(Exception):
    """Raised when Ollama is not running or not reachable."""
    pass


class OllamaGenerationError(Exception):
    """Raised when Ollama fails to generate a response."""
    pass


# ═════════════════════════════════════════════════════════════════════════════
# SINGLETON FACTORY
# ═════════════════════════════════════════════════════════════════════════════

_instance: Optional[OllamaService] = None


def get_llm_service(base_url: str = OLLAMA_BASE_URL) -> OllamaService:
    """Get or create the singleton OllamaService instance."""
    global _instance
    if _instance is None or _instance.base_url != base_url:
        _instance = OllamaService(base_url=base_url)
    return _instance


# ═════════════════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(message)s")

    llm = get_llm_service()
    health = llm.health_check()
    print(f"\n{'═' * 50}")
    print(f"  Ollama Health Check")
    print(f"{'═' * 50}")
    print(f"  Available : {health['available']}")
    print(f"  Model     : {health['model'] or 'None'}")
    print(f"  Models    : {', '.join(health['models']) or 'None'}")
    if health["error"]:
        print(f"  Error     : {health['error']}")
    print(f"{'═' * 50}")

    if health["available"]:
        print("\n  Testing generation...")
        try:
            result = llm.generate("Say hello in exactly 5 words.", max_tokens=50)
            print(f"  Response: {result}")
        except (OllamaUnavailableError, OllamaGenerationError) as e:
            print(f"  Generation failed: {e}")
    print()
