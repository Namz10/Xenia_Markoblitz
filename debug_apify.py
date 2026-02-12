import asyncio
import logging
import sys
from scrapers.apify_scraper import ApifyScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("debug")

async def test():
    scraper = ApifyScraper()
    logger.info(f"Testing ApifyScraper with token: {scraper.api_token[:10]}...")
    
    # Test LinkedIn
    logger.info("Starting LinkedIn enrichment...")
    res_li = await scraper.scrape_linkedin("https://www.linkedin.com/in/satyanadella/")
    logger.info(f"LinkedIn Result: Success={res_li.success}, Error={res_li.error}")
    
    # Test Twitter
    logger.info("Starting Twitter enrichment...")
    res_tw = await scraper.scrape_twitter("satyanadella")
    logger.info(f"Twitter Result: Success={res_tw.success}, Error={res_tw.error}")

    if not res_li.success:
        logger.error(f"LinkedIn Error details: {res_li.error}")
    if not res_tw.success:
        logger.error(f"Twitter Error details: {res_tw.error}")

if __name__ == "__main__":
    asyncio.run(test())
