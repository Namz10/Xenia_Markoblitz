"""
Abstract base scraper — defines the interface, timeout wrapper,
and standardised output format for all platform scrapers.
"""

import asyncio
import logging
import random
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import SCRAPER_TIMEOUT, USER_AGENTS

logger = logging.getLogger(__name__)


@dataclass
class ScrapeResult:
    """Standardised output from every scraper."""
    platform: str                       # 'github' | 'twitter' | 'linkedin' | 'company'
    data: Dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""                  # concatenated textual content
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    success: bool = True
    error: str = ""

    def to_dict(self) -> Dict:
        return asdict(self)


class BaseScraper(ABC):
    """Every scraper inherits from this and implements `_scrape`."""

    platform: str = "unknown"

    def __init__(self, timeout: int = SCRAPER_TIMEOUT):
        self.timeout = timeout

    async def scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        Public entry point — wraps `_scrape` in a hard timeout.
        Returns a partial/error result on timeout instead of crashing.
        """
        try:
            result = await asyncio.wait_for(
                self._scrape(target, **kwargs),
                timeout=self.timeout,
            )
            return result
        except asyncio.TimeoutError:
            logger.warning(f"[{self.platform}] Scraper timed out after {self.timeout}s for: {target}")
            return ScrapeResult(
                platform=self.platform,
                success=False,
                error=f"Timeout after {self.timeout}s",
            )
        except Exception as e:
            logger.error(f"[{self.platform}] Scraper error for {target}: {e}", exc_info=True)
            return ScrapeResult(
                platform=self.platform,
                success=False,
                error=str(e),
            )

    @abstractmethod
    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """Subclass implementation — do the actual scraping here."""
        ...

    # ── Helpers ──────────────────────────────────────────────────────────

    def _random_ua(self) -> str:
        """Shared User-Agent rotation for all scrapers."""
        return random.choice(USER_AGENTS)

    async def _human_delay(self, low: float = 1.0, high: float = 3.0):
        """Sleep for a random human-like interval."""
        await asyncio.sleep(random.uniform(low, high))

    @staticmethod
    def extract_text_blocks(elements: List) -> str:
        """Join a list of text elements, stripping whitespace."""
        return "\n".join(el.strip() for el in elements if el and el.strip())
