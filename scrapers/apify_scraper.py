import os
import requests
import logging
import asyncio
from typing import Any, Dict, List, Optional
from scrapers.base import BaseScraper, ScrapeResult
from config import REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

class ApifyScraper(BaseScraper):
    """
    Scraper that uses Apify Actors to extract LinkedIn and Twitter data.
    Ensures data is labeled as external enrichment.
    """
    platform = "external_enrichment_apify"

    def __init__(self, api_token: Optional[str] = None):
        super().__init__()
        self.api_token = api_token or "apify_api_DClXUaah0iR0ZyvEDzzgr10nJdPSUq4qqsGP"
        self.base_url = "https://api.apify.com/v2"

    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        Generic entry point. In practice, we call specialized methods.
        """
        return ScrapeResult(platform=self.platform, success=False, error="Use specialized methods")

    async def scrape_linkedin(self, profile_url: str) -> ScrapeResult:
        """
        Enriches LinkedIn profile data using Apify's LinkedIn Profile Scraper.
        """
        if not self.api_token:
            return ScrapeResult(platform="linkedin", success=False, error="Apify API Token missing")

        actor_id = "curious_coder~linkedin-profile-scraper" 
        
        logger.info(f"Enriching LinkedIn profile via Apify: {profile_url}")
        
        try:
            # 1. Start the Actor
            run_url = f"{self.base_url}/acts/{actor_id}/runs?token={self.api_token}"
            payload = {
                "urls": [profile_url],
                "proxy": {"useApifyProxy": True},
                "userAgent": self._random_ua()
            }
            
            loop = asyncio.get_event_loop()
            resp = await loop.run_in_executor(
                None, 
                lambda: requests.post(run_url, json=payload, timeout=REQUEST_TIMEOUT)
            )
            resp.raise_for_status()
            run_data = resp.json()
            run_id = run_data["data"]["id"]
            
            # 2. Wait for completion (Polling)
            # In a production environment, we'd use a more robust polling or webhook
            # For this agentic context, we'll wait a bit then fetch results
            logger.info(f"  Apify Actor started (Run ID: {run_id}). Waiting for results...")
            
            status = "RUNNING"
            max_retries = 10
            while status in ["READY", "RUNNING"] and max_retries > 0:
                await asyncio.sleep(5)
                status_url = f"{self.base_url}/actor-runs/{run_id}?token={self.api_token}"
                status_resp = await loop.run_in_executor(None, lambda: requests.get(status_url, timeout=REQUEST_TIMEOUT))
                status_data = status_resp.json()
                status = status_data["data"]["status"]
                max_retries -= 1
            
            if status != "SUCCEEDED":
                return ScrapeResult(platform="linkedin", success=False, error=f"Apify Actor failed with status: {status}")

            # 3. Get dataset results
            dataset_id = status_data["data"]["defaultDatasetId"]
            dataset_url = f"{self.base_url}/datasets/{dataset_id}/items?token={self.api_token}"
            dataset_resp = await loop.run_in_executor(None, lambda: requests.get(dataset_url, timeout=REQUEST_TIMEOUT))
            items = dataset_resp.json()
            
            if not items:
                return ScrapeResult(platform="linkedin", success=False, error="Apify returned no items")

            profile = items[0]
            
            return ScrapeResult(
                platform="linkedin",
                success=True,
                data={
                    "profile": {
                        "name": profile.get("fullName", "Unknown"),
                        "headline": profile.get("headline", ""),
                        "company": profile.get("currentCompany", {}).get("name", ""),
                        "location": profile.get("location", ""),
                        "about": profile.get("summary", "")
                    },
                    "experience": profile.get("experience", []),
                    "skills": profile.get("skills", []),
                    "source": "external_enrichment_apify"
                },
                raw_text=profile.get("summary", ""),
                metadata={"source": "external_enrichment_apify", "source_type": "primary", "apify_run_id": run_id}
            )

        except Exception as e:
            logger.error(f"Apify LinkedIn enrichment failed: {e}")
            return ScrapeResult(platform="linkedin", success=False, error=str(e))

    async def scrape_twitter(self, handle: str) -> ScrapeResult:
        """
        Enriches Twitter content using Apify's Twitter Scraper.
        """
        if not self.api_token:
            return ScrapeResult(platform="twitter", success=False, error="Apify API Token missing")

        actor_id = "danek~twitter-profile"
        
        logger.info(f"Enriching Twitter content via Apify: @{handle}")
        
        try:
            run_url = f"{self.base_url}/acts/{actor_id}/runs?token={self.api_token}"
            payload = {"usernames": [handle]} # User actor likely uses 'usernames'
            
            loop = asyncio.get_event_loop()
            resp = await loop.run_in_executor(
                None, 
                lambda: requests.post(run_url, json=payload, timeout=REQUEST_TIMEOUT)
            )
            resp.raise_for_status()
            run_data = resp.json()
            run_id = run_data["data"]["id"]
            
            # Polling logic
            status = "RUNNING"
            max_retries = 10
            while status in ["READY", "RUNNING"] and max_retries > 0:
                await asyncio.sleep(5)
                status_url = f"{self.base_url}/actor-runs/{run_id}?token={self.api_token}"
                status_resp = await loop.run_in_executor(None, lambda: requests.get(status_url, timeout=REQUEST_TIMEOUT))
                status_data = status_resp.json()
                status = status_data["data"]["status"]
                max_retries -= 1
            
            if status != "SUCCEEDED":
                return ScrapeResult(platform="twitter", success=False, error=f"Apify Actor failed with status: {status}")

            dataset_id = status_data["data"]["defaultDatasetId"]
            dataset_url = f"{self.base_url}/datasets/{dataset_id}/items?token={self.api_token}"
            dataset_resp = await loop.run_in_executor(None, lambda: requests.get(dataset_url, timeout=REQUEST_TIMEOUT))
            items = dataset_resp.json()
            
            if not items:
                return ScrapeResult(platform="twitter", success=False, error="Apify returned no items")

            # danek/twitter-profile or similar actors
            profile = items[0]
            # Try multiple common keys for description and name
            desc = profile.get("description") or profile.get("biography") or profile.get("legacy", {}).get("description", "")
            name = profile.get("name") or profile.get("legacy", {}).get("name", "")
            screen_name = profile.get("screen_name") or profile.get("legacy", {}).get("screen_name", handle)
            followers = profile.get("followers_count") or profile.get("legacy", {}).get("followers_count", 0)
            loc = profile.get("location") or profile.get("legacy", {}).get("location", "")
            
            return ScrapeResult(
                platform="twitter",
                success=True,
                data={
                    "profile": {
                        "name": name,
                        "handle": screen_name,
                        "description": desc,
                        "location": loc,
                        "followers_count": followers,
                    },
                    "source": "external_enrichment_apify"
                },
                raw_text=desc,
                metadata={"source": "external_enrichment_apify", "source_type": "primary", "apify_run_id": run_id, "handle": screen_name}
            )

        except Exception as e:
            logger.error(f"Apify Twitter enrichment failed: {e}")
            return ScrapeResult(platform="twitter", success=False, error=str(e))
