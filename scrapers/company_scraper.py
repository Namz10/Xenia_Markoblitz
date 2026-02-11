"""
Company Scraper — Multi-source news and signal aggregator.
Uses DuckDuckGo HTML search (no API key) and direct website parsing
to surface funding, hiring, product launches, and news.
"""

import asyncio
import logging
import re
from typing import Any, Dict, List
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from config import REQUEST_TIMEOUT, SEARCH_ENGINE_URL
from scrapers.base import BaseScraper, ScrapeResult

logger = logging.getLogger(__name__)


class CompanyScraper(BaseScraper):
    platform = "company"

    # Search queries to surface different signal types
    SIGNAL_QUERIES = {
        "news": '"{company}" news OR announcement',
        "funding": '"{company}" funding OR raised OR investment OR series',
        "hiring": '"{company}" hiring OR careers OR "we\'re hiring" OR "join us"',
        "product": '"{company}" launch OR product OR release OR feature',
    }

    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        `target` = company name, e.g. "Stripe"
        """
        company = target.strip()
        loop = asyncio.get_event_loop()

        # Run all signal queries in parallel
        signal_results = {}
        tasks = []
        for signal_type, query_template in self.SIGNAL_QUERIES.items():
            query = query_template.replace("{company}", company)
            tasks.append((
                signal_type,
                loop.run_in_executor(None, self._search_ddg, query),
            ))

        for signal_type, task in tasks:
            try:
                results = await task
                signal_results[signal_type] = results
            except Exception as e:
                logger.debug(f"Signal query failed for {signal_type}: {e}")
                signal_results[signal_type] = []

        # ── Company website parsing ──────────────────────────────────────
        website_info = await loop.run_in_executor(
            None, self._scrape_company_website, company
        )

        # ── Deduplicate and structure ────────────────────────────────────
        all_results = []
        seen_titles = set()
        for signal_type, results in signal_results.items():
            for r in results:
                title = r.get("title", "").lower().strip()
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    r["signal_type"] = signal_type
                    all_results.append(r)

        # ── Assess signals ───────────────────────────────────────────────
        signals = self._assess_signals(signal_results)

        data = {
            "company_name": company,
            "search_results": all_results[:30],
            "signals": signals,
            "website_info": website_info,
        }

        raw_text_parts = [
            *[r.get("title", "") + " " + r.get("snippet", "") for r in all_results],
            website_info.get("description", ""),
            website_info.get("about_text", ""),
        ]
        raw_text = "\n".join(t for t in raw_text_parts if t)

        return ScrapeResult(
            platform=self.platform,
            data=data,
            raw_text=raw_text,
            metadata={"company": company, "total_results": len(all_results)},
        )

    # ── DuckDuckGo HTML search ───────────────────────────────────────────

    def _search_ddg(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search DuckDuckGo HTML-only endpoint (no JS, no API key)."""
        results = []
        try:
            resp = requests.post(
                SEARCH_ENGINE_URL,
                data={"q": query},
                headers={
                    "User-Agent": self._random_ua(),
                    "Referer": "https://duckduckgo.com/",
                },
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")

            for result in soup.select(".result")[:max_results]:
                title_el = result.select_one(".result__title a")
                snippet_el = result.select_one(".result__snippet")

                if title_el:
                    title = title_el.get_text(strip=True)
                    url = title_el.get("href", "")
                    snippet = snippet_el.get_text(strip=True) if snippet_el else ""

                    results.append({
                        "title": title,
                        "url": url,
                        "snippet": snippet[:300],
                    })
        except Exception as e:
            logger.debug(f"DuckDuckGo search failed: {e}")

        return results

    # ── Company website parsing ──────────────────────────────────────────

    def _scrape_company_website(self, company: str) -> Dict:
        """Try to find and parse the company's main website."""
        info = {}
        try:
            # Search for the main website
            results = self._search_ddg(f"{company} official website")
            if not results:
                return info

            # Pick the first result that looks like a company domain
            company_url = ""
            company_lower = company.lower().replace(" ", "")
            for r in results[:5]:
                url = r.get("url", "")
                if company_lower in url.lower().replace("-", "").replace(".", ""):
                    company_url = url
                    break

            if not company_url and results:
                company_url = results[0].get("url", "")

            if not company_url:
                return info

            info["website_url"] = company_url

            # Fetch the homepage
            resp = requests.get(
                company_url,
                headers={"User-Agent": self._random_ua()},
                timeout=REQUEST_TIMEOUT,
            )
            soup = BeautifulSoup(resp.text, "lxml")

            # Title
            title_tag = soup.find("title")
            if title_tag:
                info["title"] = title_tag.get_text(strip=True)

            # Meta description
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc:
                info["description"] = meta_desc.get("content", "")[:500]

            # Try to find an "about" page link
            about_link = None
            for a in soup.find_all("a", href=True):
                href = a["href"].lower()
                if "about" in href:
                    about_link = a["href"]
                    if not about_link.startswith("http"):
                        about_link = company_url.rstrip("/") + "/" + about_link.lstrip("/")
                    break

            if about_link:
                try:
                    about_resp = requests.get(
                        about_link,
                        headers={"User-Agent": self._random_ua()},
                        timeout=REQUEST_TIMEOUT,
                    )
                    about_soup = BeautifulSoup(about_resp.text, "lxml")
                    # Get main text content
                    for tag in about_soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()
                    about_text = about_soup.get_text(separator=" ", strip=True)[:1000]
                    info["about_text"] = about_text
                except Exception:
                    pass

        except Exception as e:
            logger.debug(f"Company website scrape failed: {e}")

        return info

    # ── Signal assessment ────────────────────────────────────────────────

    @staticmethod
    def _assess_signals(signal_results: Dict[str, List]) -> Dict:
        """Assess company signals from search results."""
        signals = {
            "is_hiring": len(signal_results.get("hiring", [])) > 2,
            "recent_funding": any(
                any(kw in r.get("snippet", "").lower() for kw in ["million", "billion", "raised", "series"])
                for r in signal_results.get("funding", [])
            ),
            "product_activity": len(signal_results.get("product", [])) > 1,
            "media_presence": len(signal_results.get("news", [])) > 3,
            "growth_indicators": [],
        }

        # Derive growth indicators
        if signals["is_hiring"]:
            signals["growth_indicators"].append("Active hiring (growth phase)")
        if signals["recent_funding"]:
            signals["growth_indicators"].append("Recent funding round")
        if signals["product_activity"]:
            signals["growth_indicators"].append("Active product development")
        if signals["media_presence"]:
            signals["growth_indicators"].append("Strong media coverage")

        return signals
