"""
Unit tests for the GitHub scraper — uses mock API responses.
"""

import json
from unittest.mock import MagicMock, patch

import pytest

# We need to add the parent dir to sys.path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scrapers.github_scraper import GitHubScraper


# ── Mock data ────────────────────────────────────────────────────────────────

MOCK_USER = {
    "login": "testuser",
    "name": "Test User",
    "bio": "Full-stack developer passionate about open source",
    "company": "TestCorp",
    "location": "San Francisco, CA",
    "blog": "https://testuser.dev",
    "public_repos": 42,
    "followers": 150,
    "following": 30,
    "created_at": "2015-01-15T00:00:00Z",
    "avatar_url": "https://avatars.githubusercontent.com/u/12345",
}

MOCK_REPOS = [
    {
        "name": "awesome-project",
        "description": "A blazing fast web framework",
        "language": "Python",
        "stargazers_count": 500,
        "forks_count": 50,
        "html_url": "https://github.com/testuser/awesome-project",
        "updated_at": "2024-01-10T00:00:00Z",
        "topics": ["python", "web", "framework"],
    },
    {
        "name": "data-tools",
        "description": "ETL pipeline utilities",
        "language": "Python",
        "stargazers_count": 120,
        "forks_count": 15,
        "html_url": "https://github.com/testuser/data-tools",
        "updated_at": "2024-01-05T00:00:00Z",
        "topics": ["data", "etl"],
    },
    {
        "name": "rust-experiments",
        "description": "Learning Rust through small projects",
        "language": "Rust",
        "stargazers_count": 25,
        "forks_count": 3,
        "html_url": "https://github.com/testuser/rust-experiments",
        "updated_at": "2023-12-20T00:00:00Z",
        "topics": ["rust", "learning"],
    },
]

MOCK_EVENTS = [
    {
        "type": "PushEvent",
        "repo": {"name": "testuser/awesome-project"},
        "payload": {
            "commits": [
                {"message": "feat: add caching layer for API responses"},
                {"message": "fix: resolve race condition in worker pool"},
            ]
        },
    },
    {"type": "WatchEvent", "repo": {"name": "some/other-repo"}, "payload": {}},
    {"type": "PushEvent", "repo": {"name": "testuser/data-tools"}, "payload": {
        "commits": [{"message": "refactor: simplify ETL pipeline config"}]
    }},
]


# ── Tests ────────────────────────────────────────────────────────────────────

@pytest.fixture
def scraper():
    return GitHubScraper(timeout=30)


class TestGitHubScraper:

    @patch("scrapers.github_scraper.requests.get")
    @pytest.mark.asyncio
    async def test_scrape_basic_profile(self, mock_get, scraper):
        """Test that basic profile info is extracted correctly."""
        def side_effect(url, **kwargs):
            resp = MagicMock()
            resp.status_code = 200
            if "/users/testuser/repos" in url:
                resp.json.return_value = MOCK_REPOS
            elif "/users/testuser/events" in url:
                resp.json.return_value = MOCK_EVENTS
            elif "/users/testuser" in url:
                resp.json.return_value = MOCK_USER
            else:
                # Contribution graph / README fallback
                resp.text = "<html><body></body></html>"
            resp.raise_for_status = MagicMock()
            return resp

        mock_get.side_effect = side_effect

        result = await scraper.scrape("testuser")

        assert result.success is True
        assert result.platform == "github"
        assert result.data["profile"]["name"] == "Test User"
        assert result.data["profile"]["company"] == "TestCorp"
        assert result.data["profile"]["followers"] == 150

    @patch("scrapers.github_scraper.requests.get")
    @pytest.mark.asyncio
    async def test_scrape_repos_and_tech_stack(self, mock_get, scraper):
        """Test repo analysis and tech stack extraction."""
        def side_effect(url, **kwargs):
            resp = MagicMock()
            resp.status_code = 200
            if "/repos" in url:
                resp.json.return_value = MOCK_REPOS
            elif "/events" in url:
                resp.json.return_value = MOCK_EVENTS
            elif "/users/" in url:
                resp.json.return_value = MOCK_USER
            else:
                resp.text = "<html></html>"
            resp.raise_for_status = MagicMock()
            return resp

        mock_get.side_effect = side_effect

        result = await scraper.scrape("testuser")

        assert "Python" in result.data["tech_stack"]
        assert result.data["total_stars"] == 645  # 500 + 120 + 25
        assert len(result.data["top_repos"]) == 3

    @patch("scrapers.github_scraper.requests.get")
    @pytest.mark.asyncio
    async def test_scrape_raw_text(self, mock_get, scraper):
        """Test that raw text corpus is built."""
        def side_effect(url, **kwargs):
            resp = MagicMock()
            resp.status_code = 200
            if "/repos" in url:
                resp.json.return_value = MOCK_REPOS
            elif "/events" in url:
                resp.json.return_value = MOCK_EVENTS
            elif "/users/" in url:
                resp.json.return_value = MOCK_USER
            else:
                resp.text = "<html></html>"
            resp.raise_for_status = MagicMock()
            return resp

        mock_get.side_effect = side_effect

        result = await scraper.scrape("testuser")

        assert "open source" in result.raw_text
        assert "caching layer" in result.raw_text

    @patch("scrapers.github_scraper.requests.get")
    @pytest.mark.asyncio
    async def test_scrape_timeout(self, mock_get):
        """Test that timeout produces graceful error."""
        import asyncio

        def slow_response(url, **kwargs):
            import time
            time.sleep(5)

        mock_get.side_effect = slow_response
        scraper = GitHubScraper(timeout=1)
        result = await scraper.scrape("testuser")

        assert result.success is False
        assert "Timeout" in result.error

    def test_engagement_calc(self, scraper):
        """Test engagement score calculation."""
        engagement = scraper._calc_engagement(
            user={"followers": 150, "public_repos": 42},
            repos=MOCK_REPOS,
            events=MOCK_EVENTS,
        )
        assert 0 <= engagement["score"] <= 100
        assert engagement["tier"] in ("casual", "moderate", "active", "elite")
