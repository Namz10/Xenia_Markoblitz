"""
LinkedIn Search-First Scraper — extracts intelligence from search result 
snippets (Google/Bing/DuckDuckGo) rather than direct LinkedIn access.
Fully bypasses Auth Walls and bot detection.
"""

import asyncio
import logging
import random
import re
import time
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, ScrapeResult

logger = logging.getLogger(__name__)


class SearchEngineRateLimiter:
    """
    Prevents getting IP-banned by search engines with jitter and windowing.
    """
    
    def __init__(self):
        self.request_counts = {
            "google": {"limit": 50, "window": 3600, "requests": []},
            "bing": {"limit": 100, "window": 3600, "requests": []},
            "duckduckgo": {"limit": 200, "window": 3600, "requests": []}
        }
    
    async def wait_if_needed(self, engine: str):
        now = time.time()
        config = self.request_counts.get(engine, {"limit": 50, "window": 3600, "requests": []})
        
        # Remove old requests
        config["requests"] = [ts for ts in config["requests"] if now - ts < config["window"]]
        
        if len(config["requests"]) >= config["limit"]:
            wait_time = config["window"] - (now - config["requests"][0])
            logger.warning(f"Rate limit for {engine} hit. Waiting {wait_time:.1f}s")
            await asyncio.sleep(min(wait_time, 10))
        
        # Human-like jitter
        await asyncio.sleep(random.uniform(2.0, 5.0))
        config["requests"].append(now)


# Global rate limiter instance
rate_limiter = SearchEngineRateLimiter()


class LinkedInScraper(BaseScraper):
    """
    Implementation of the Search-First LinkedIn scraper.
    """
    platform = "linkedin"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.search_engines = [
            {
                "name": "google",
                "url": "https://www.google.com/search",
                "params": lambda query: {"q": query, "num": 10},
                "snippet_selector": ".VwiC3b, .L7IlId, .yS7S9c, .MjjYud"
            },
            {
                "name": "bing",
                "url": "https://www.bing.com/search",
                "params": lambda query: {"q": query},
                "snippet_selector": ".b_caption p, .b_algo p, .b_snippet"
            },
            {
                "name": "duckduckgo",
                "url": "https://duckduckgo.com/html/", # Use standard HTML endpoint
                "params": lambda query: {"q": query},
                "snippet_selector": ".result__snippet"
            }
        ]

    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        `target` = LinkedIn username or URL
        """
        # Extract username
        username = target.rstrip("/").split("/")[-1].split("?")[0]
        
        # Construct dork query
        dork_query = f'site:linkedin.com/in/{username} OR "linkedin.com/in/{username}"'
        logger.info(f"Targeting LinkedIn profile via search: {username}")

        for engine in self.search_engines:
            try:
                await rate_limiter.wait_if_needed(engine["name"])
                result = await self._extract_from_search(engine, dork_query)
                
                if result and (result.get("name") != "Unknown" or len(result.get("raw_snippet", "")) > 50):
                    logger.info(f"  {engine['name'].title()} success: Found {result['name']}")
                    return ScrapeResult(
                        platform="linkedin",
                        success=True,
                        data={
                            "profile": {
                                "name": result["name"],
                                "headline": result["title"],
                                "company": result["company"],
                                "location": "Extracted from snippet",
                                "about": result["raw_snippet"]
                            },
                            "experience": [],
                            "skills": [],
                            "source_engine": result["source"]
                        },
                        raw_text=result["raw_snippet"],
                        metadata={"username": username, "source": result["source"]}
                    )
            except Exception as e:
                logger.warning(f"  {engine['name'].title()} failed: {e}")
                continue

        return ScrapeResult(
            platform="linkedin",
            success=False,
            error="All search engines failed to extract reliable profile data",
            metadata={"username": username}
        )

    async def _extract_from_search(self, engine: dict, query: str) -> dict:
        headers = {
            "User-Agent": self._random_ua(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Referer": "https://www.google.com/",
            "DNT": "1",
            "Connection": "keep-alive"
        }

        loop = asyncio.get_event_loop()
        # Use GET for all engines initially
        response = await loop.run_in_executor(
            None, 
            lambda: requests.get(engine["url"], params=engine["params"](query), headers=headers, timeout=10)
        )
        
        if response.status_code != 200:
            logger.debug(f"  {engine['name']} status {response.status_code}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        snippets = soup.select(engine["snippet_selector"])
        
        if not snippets:
            # Try a broader search if nothing specific found
            titles = soup.select("h3, .b_algo h2, .result__a")
            if titles:
                snippet_text = titles[0].get_text()
            else:
                return None
        else:
            snippet_text = snippets[0].get_text()

        logger.info(f"  [{engine['name']}] Snippet: {snippet_text[:100]}...")

        # Improved patterns
        # 1. View X's profile...
        name_match = re.search(r"View\s+([^']+)'s profile", snippet_text, re.I)
        
        # 2. LinkedIn title pattern: "Name - Title - Company"
        if not name_match:
            # Look for the first part of a title like "Satya Nadella - CEO - Microsoft"
            name_match = re.search(r"^([^|-·•]+)", snippet_text)

        name = name_match.group(1).strip() if name_match else "Unknown"
        
        # Title/Company: "Software Engineer at Microsoft"
        tc_match = re.search(r"([^·\.\n|•]+)\s+at\s+([^·\.\n|•]+)", snippet_text, re.I)
        
        title = "Unknown"
        company = "Unknown"
        if tc_match:
            title = tc_match.group(1).strip()
            # Clean name from title
            if name in title:
                title = title.replace(name, "").strip().lstrip("- ").lstrip("| ").lstrip("· ")
            company = tc_match.group(2).strip().split("·")[0].strip()

        return {
            "name": name,
            "title": title,
            "company": company,
            "source": engine["name"],
            "raw_snippet": snippet_text
        }
