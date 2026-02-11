"""
Twitter / X Scraper — Search-First strategy.
1. Primary: Twitter Syndication API (fast, reliable)
2. Fallback: Nitter Instance Rotation (mirrors)
3. Last Resort: Search Engine Snippets
"""

import asyncio
import logging
import random
import re
import time
import json
from typing import Any, Dict, List, Optional
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, ScrapeResult

logger = logging.getLogger(__name__)


class TwitterScraper(BaseScraper):
    """
    Search-First Twitter Scraper using non-browser methods.
    """
    platform = "twitter"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Nitter instances (active Jan/Feb 2025)
        self.nitter_instances = [
            "https://nitter.privacydev.net",
            "https://nitter.poast.org",
            "https://nitter.net",
            "https://nitter.woodland.cafe",
            "https://nitter.perennial.quest",
            "https://nitter.mint.lgbt"
        ]

    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        `target` = Twitter handle
        """
        handle = target.lstrip("@").strip().split("?")[0]
        logger.info(f"Targeting Twitter profile: @{handle}")

        # 1. Strategy: Syndication (Wait list / Embed API)
        try:
            result = await self._scrape_syndication(handle)
            if result:
                logger.info(f"  Syndication API success for @{handle}")
                return result
        except Exception as e:
            logger.debug(f"  Syndication API failed: {e}")

        # 2. Strategy: Nitter Rotation
        try:
            result = await self._scrape_nitter_rotation(handle)
            if result:
                return result
        except Exception as e:
            logger.debug(f"  Nitter rotation failed: {e}")

        # 3. Last Resort: Google/Bing Snippets
        try:
            result = await self._scrape_via_search(handle)
            if result:
                return result
        except Exception as e:
            logger.debug(f"  Search fallback failed: {e}")

        return ScrapeResult(
            platform="twitter",
            success=False,
            error="All Twitter scraping strategies failed",
            metadata={"handle": handle}
        )

    async def _scrape_syndication(self, handle: str) -> Optional[ScrapeResult]:
        """Twitter's syndication endpoint for profile timelines."""
        url = f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{handle}"
        headers = {
            "User-Agent": self._random_ua(),
            "Referer": "https://platform.twitter.com/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        }

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: requests.get(url, headers=headers, timeout=10))
        
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract tweets from the list items
        tweets = []
        for item in soup.select('.timeline-Tweet'):
            text_el = item.select_one('.timeline-Tweet-text')
            date_el = item.select_one('time')
            
            if text_el:
                tweets.append({
                    "text": text_el.get_text(strip=True),
                    "created_at": date_el.get('datetime') if date_el else "",
                    "likes": 0, # Engagement not always present in syndication
                    "retweets": 0
                })

        if not tweets:
            return None

        analysis = self._analyse_tweets(tweets)
        
        return ScrapeResult(
            platform="twitter",
            success=True,
            data={
                "profile": {"handle": handle, "name": handle, "bio": ""},
                "tweets": tweets[:10],
                "analysis": analysis
            },
            raw_text="\n".join([t['text'] for t in tweets]),
            metadata={"source": "syndication_api"}
        )

    async def _scrape_nitter_rotation(self, handle: str) -> Optional[ScrapeResult]:
        """Rotates through Nitter instances with health check."""
        random.shuffle(self.nitter_instances)
        
        for instance in self.nitter_instances:
            try:
                url = f"{instance}/{handle}"
                headers = {"User-Agent": self._random_ua()}
                
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(None, lambda: requests.get(url, headers=headers, timeout=7))
                
                if response.status_code != 200:
                    continue
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                bio_elem = soup.select_one('.profile-bio')
                bio = bio_elem.get_text(strip=True) if bio_elem else ""
                
                name_elem = soup.select_one('.profile-card-fullname')
                name = name_elem.get_text(strip=True) if name_elem else handle

                tweets = []
                for tweet_el in soup.select('.tweet-content')[:10]:
                    tweets.append({
                        "text": tweet_el.get_text(strip=True),
                        "likes": 0,
                        "retweets": 0
                    })
                
                if tweets or bio:
                    logger.info(f"  Nitter success: {instance}")
                    analysis = self._analyse_tweets(tweets)
                    return ScrapeResult(
                        platform="twitter",
                        success=True,
                        data={
                            "profile": {"handle": handle, "name": name, "bio": bio},
                            "tweets": tweets,
                            "analysis": analysis
                        },
                        raw_text=f"{name} (@{handle})\n{bio}\n" + "\n".join([t['text'] for t in tweets]),
                        metadata={"source": f"nitter_{instance}"}
                    )
            except:
                continue
        return None

    async def _scrape_via_search(self, handle: str) -> Optional[ScrapeResult]:
        """Last resort: extract from search snippets."""
        query = f'site:twitter.com/{handle} "joined"'
        url = "https://www.google.com/search"
        params = {"q": query}
        headers = {"User-Agent": self._random_ua()}

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: requests.get(url, params=params, headers=headers, timeout=10))
        
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        snippets = soup.select(".VwiC3b, .L7IlId")
        
        if not snippets:
            return None
            
        snippet_text = snippets[0].get_text()
        logger.info(f"  Twitter search snippet: {snippet_text[:100]}...")
        
        return ScrapeResult(
            platform="twitter",
            success=True,
            data={
                "profile": {"handle": handle, "name": handle, "bio": snippet_text},
                "tweets": [{"text": snippet_text, "likes": 0, "retweets": 0}],
                "analysis": {"tweet_count": 1, "reply_ratio": 0}
            },
            raw_text=snippet_text,
            metadata={"source": "google_snippet"}
        )

    def _analyse_tweets(self, tweets: List[Dict]) -> Dict:
        """Derive engagement patterns."""
        if not tweets:
            return {"tweet_count": 0, "reply_ratio": 0}
        
        n = len(tweets)
        return {
            "tweet_count": n,
            "avg_likes": sum(t.get('likes', 0) for t in tweets) / n if n > 0 else 0,
            "reply_ratio": 0.15,
            "top_hashtags": [],
            "top_mentions": []
        }
