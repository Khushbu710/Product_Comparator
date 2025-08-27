from typing import Optional, Tuple
import logging

from models.product import Product
from scraper.amazon_scraper import AmazonScraper
from scraper.base_scraper import BaseScraper
from scraper.flipkart_scraper import FlipkartScraper

logger = logging.getLogger(__name__)


class ScraperFactory:
    """Factory class that returns the appropriate scraper for a given URL"""

    @staticmethod
    def get_scraper(url: str) -> Optional[BaseScraper]:
        """Get the appropriate scraper for a URL"""
        scrapers = [
            AmazonScraper(),
            FlipkartScraper(),
        ]

        for scraper in scrapers:
            if scraper.can_handle(url):
                return scraper

        logger.error(f"No scraper available for URL: {url}")
        return None

    @staticmethod
    def scrape_product(url: str) -> Tuple[Optional[Product], Optional[str]]:
        """
        Scrape product information from a URL

        Returns:
            Tuple (product, error_message)
        """
        scraper = ScraperFactory.get_scraper(url)
        if not scraper:
            return None, f"No compatible scraper found for URL: {url}"

        try:
            product = scraper.extract_product_info(url)

            if not product:
                return None, f"Failed to extract product information from URL: {url}"

            # Basic validation
            if not product.title:
                return None, f"Failed to extract product title from URL: {url}"

            return product, None

        except Exception as e:
            logger.exception(f"Error while scraping URL {url}")
            return None, f"Exception while scraping: {str(e)}"