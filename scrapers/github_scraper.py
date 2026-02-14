"""
GitHub Scraper — uses the public REST API v3 (no auth required, 60 req/hr)
with optional token for higher limits.  Falls back to HTML scraping for
contribution-graph data.
"""

import asyncio
import logging
import re
from collections import Counter
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup

from config import GITHUB_API_BASE, GITHUB_TOKEN, REQUEST_TIMEOUT
from scrapers.base import BaseScraper, ScrapeResult

logger = logging.getLogger(__name__)


class GitHubScraper(BaseScraper):
    platform = "github"

    def _headers(self) -> Dict[str, str]:
        h = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": self._random_ua(),
        }
        if GITHUB_TOKEN:
            h["Authorization"] = f"token {GITHUB_TOKEN}"
        return h

    # ── API helpers ──────────────────────────────────────────────────────

    def _get(self, endpoint: str) -> Dict:
        url = f"{GITHUB_API_BASE}{endpoint}"
        resp = requests.get(url, headers=self._headers(), timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json()

    # ── Main scrape ──────────────────────────────────────────────────────

    async def _scrape(self, target: str, **kwargs) -> ScrapeResult:
        """
        `target` = GitHub username, e.g. "torvalds"
        """
        username = target.strip().strip("/").split("/")[-1]
        loop = asyncio.get_event_loop()

        # Fetch user profile + repos concurrently in the thread pool
        user_data, repos_data, events_data = await asyncio.gather(
            loop.run_in_executor(None, self._get, f"/users/{username}"),
            loop.run_in_executor(None, self._get, f"/users/{username}/repos?per_page=30&sort=stars&direction=desc"),
            loop.run_in_executor(None, self._get, f"/users/{username}/events/public?per_page=30"),
        )

        # ── Profile info ─────────────────────────────────────────────────
        profile = {
            "name": user_data.get("name", username),
            "bio": user_data.get("bio", ""),
            "company": user_data.get("company", ""),
            "location": user_data.get("location", ""),
            "blog": user_data.get("blog", ""),
            "public_repos": user_data.get("public_repos", 0),
            "followers": user_data.get("followers", 0),
            "following": user_data.get("following", 0),
            "created_at": user_data.get("created_at", ""),
            "avatar_url": user_data.get("avatar_url", ""),
        }

        # ── Repositories analysis ────────────────────────────────────────
        language_counter = Counter()
        top_repos = []
        total_stars = 0
        total_forks = 0

        for repo in repos_data:
            lang = repo.get("language")
            if lang:
                language_counter[lang] += 1

            stars = repo.get("stargazers_count", 0)
            forks = repo.get("forks_count", 0)
            total_stars += stars
            total_forks += forks

            top_repos.append({
                "name": repo.get("name", ""),
                "description": repo.get("description", ""),
                "language": lang or "N/A",
                "stars": stars,
                "forks": forks,
                "url": repo.get("html_url", ""),
                "updated_at": repo.get("updated_at", ""),
                "topics": repo.get("topics", []),
            })

        tech_stack = [lang for lang, _ in language_counter.most_common(10)]

        # ── Activity / events ────────────────────────────────────────────
        event_types = Counter()
        recent_commits = []
        for ev in events_data:
            event_types[ev.get("type", "")] += 1
            if ev.get("type") == "PushEvent":
                for commit in ev.get("payload", {}).get("commits", [])[:3]:
                    recent_commits.append({
                        "repo": ev.get("repo", {}).get("name", ""),
                        "message": commit.get("message", "")[:200],
                    })

        # ── Contribution graph (HTML fallback) ───────────────────────────
        contributions = await loop.run_in_executor(
            None, self._scrape_contribution_graph, username
        )

        # ── README quality heuristic ─────────────────────────────────────
        readme_score = self._assess_readme_quality(top_repos[:5], loop)

        # ── Aggregate ────────────────────────────────────────────────────
        data = {
            "profile": profile,
            "top_repos": top_repos[:10],
            "tech_stack": tech_stack,
            "language_distribution": dict(language_counter.most_common(10)),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "event_summary": dict(event_types.most_common(10)),
            "recent_commits": recent_commits[:10],
            "contributions": contributions,
            "readme_quality_score": readme_score,
            "open_source_engagement": self._calc_engagement(user_data, repos_data, events_data),
        }

        # Build raw text corpus for NLP
        text_parts = [
            profile.get("bio", ""),
            profile.get("name", ""),
            *[r.get("description", "") or "" for r in top_repos],
            *[c.get("message", "") for c in recent_commits],
        ]
        raw_text = "\n".join(t for t in text_parts if t)

        logger.info("[GITHUB RAW DATA]")
        logger.info(data)
        return ScrapeResult(
            platform=self.platform,
            data=data,
            raw_text=raw_text,
            metadata={
                "username": username,
                "api_source": "github_rest_v3",
                "repos_fetched": len(repos_data),
                "events_fetched": len(events_data),
            },
        )

    # ── Contribution Graph (HTML) ────────────────────────────────────────

    def _scrape_contribution_graph(self, username: str) -> Dict:
        """Scrape the contribution summary from the profile page."""
        try:
            url = f"https://github.com/{username}"
            resp = requests.get(
                url,
                headers={
                    "User-Agent": self._random_ua(),
                    "Accept": "application/vnd.github.v3+json",
                },
                timeout=REQUEST_TIMEOUT,
            )
            soup = BeautifulSoup(resp.text, "lxml")

            # Contribution count text
            contrib_text = ""
            h2 = soup.find("h2", class_="f4 text-normal mb-2")
            if h2:
                contrib_text = h2.get_text(strip=True)

            # Contribution calendar cells
            cells = soup.select("td.ContributionCalendar-day")
            total_cells = len(cells)
            active_cells = sum(
                1 for c in cells
                if c.get("data-level", "0") != "0"
            )

            return {
                "summary_text": contrib_text,
                "calendar_total_days": total_cells,
                "calendar_active_days": active_cells,
                "activity_ratio": round(active_cells / max(total_cells, 1), 2),
            }
        except Exception as e:
            logger.debug(f"Contribution graph scrape failed: {e}")
            return {}

    # ── README Quality ───────────────────────────────────────────────────

    def _assess_readme_quality(self, repos: List[Dict], loop) -> float:
        """
        Quick heuristic: fetch README for top repos and score based on length,
        presence of headers, images, badges, etc.
        """
        scores = []
        for repo in repos[:3]:
            try:
                repo_name = repo.get("name", "")
                # The name from events is "user/repo", from repos list it's just "repo"
                url = repo.get("url", "")
                if not url:
                    continue
                # Derive raw README url
                parts = url.replace("https://github.com/", "").split("/")
                if len(parts) >= 2:
                    raw_url = f"https://raw.githubusercontent.com/{parts[0]}/{parts[1]}/HEAD/README.md"
                    resp = requests.get(raw_url, timeout=5)
                    if resp.status_code == 200:
                        text = resp.text
                        score = 0.0
                        if len(text) > 500:
                            score += 0.3
                        if len(text) > 2000:
                            score += 0.2
                        if re.search(r"^#{1,3}\s", text, re.MULTILINE):
                            score += 0.2
                        if "![" in text:
                            score += 0.15
                        if "badge" in text.lower() or "shield" in text.lower():
                            score += 0.15
                        scores.append(min(score, 1.0))
            except Exception:
                pass
        return round(sum(scores) / max(len(scores), 1), 2)

    # ── Engagement Score ─────────────────────────────────────────────────

    @staticmethod
    def _calc_engagement(user: Dict, repos: List, events: List) -> Dict:
        """Compute an open-source engagement score (0-100)."""
        score = 0
        followers = user.get("followers", 0)
        public_repos = user.get("public_repos", 0)

        # Follower tier
        if followers > 1000:
            score += 30
        elif followers > 100:
            score += 20
        elif followers > 10:
            score += 10

        # Repo count
        if public_repos > 50:
            score += 20
        elif public_repos > 10:
            score += 10

        # Recent activity
        if len(events) > 20:
            score += 25
        elif len(events) > 5:
            score += 15

        # Stars on repos
        total_stars = sum(r.get("stargazers_count", 0) for r in repos)
        if total_stars > 1000:
            score += 25
        elif total_stars > 100:
            score += 15
        elif total_stars > 10:
            score += 5

        return {"score": min(score, 100), "tier": _tier(min(score, 100))}


def _tier(score: int) -> str:
    if score >= 80:
        return "elite"
    if score >= 60:
        return "active"
    if score >= 30:
        return "moderate"
    return "casual"
