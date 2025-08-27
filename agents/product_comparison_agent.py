from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, Optional, Tuple

from analyzer.comparison_engine import ComparisonEngine
from analyzer.review_analyzer import ReviewAnalyzer
from models.product import Product
from scraper.scraper_factory import ScraperFactory

logger = logging.getLogger(__name__)


class ProductComparisonAgent:
    """Agent that compares products from e-commerce websites"""

    def __init__(self):
        self.comparison_engine = ComparisonEngine()
        self.review_analyzer = ReviewAnalyzer()
        self.cache_dir = os.path.join(os.getcwd(), "cache")
        os.makedirs(self.cache_dir, exist_ok=True)

    def compare_products(self, url1: str, url2: str) -> Dict[str, Any]:
        """
        Compare two products by their URLs.

        Returns:
            Dictionary containing comparison results or error details
        """
        logger.info(f"Comparing products: {url1} and {url2}")

        # Check cache first
        cached_result = self._check_cache(url1, url2)
        if cached_result:
            logger.info("Using cached comparison result")
            return cached_result

        # Scrape product 1
        logger.info(f"Scraping product 1: {url1}")
        product1, error1 = ScraperFactory.scrape_product(url1)

        # Scrape product 2
        logger.info(f"Scraping product 2: {url2}")
        product2, error2 = ScraperFactory.scrape_product(url2)

        # Handle scraping errors
        if error1 or error2:
            error_details: Dict[str, str] = {}
            if error1:
                error_details["product1_error"] = error1
            if error2:
                error_details["product2_error"] = error2
            logger.error(f"Scraping errors: {error_details}")
            return {
                "error": "Unable to scrape one or more products",
                "details": error_details,
            }

        if not product1 or not product2:
            return {"error": "Failed to scrape product information"}

        # Analyze reviews for pros and cons
        logger.info("Analyzing reviews for product 1")
        product1.pros, product1.cons = self.review_analyzer.analyze_product_reviews(
            product1
        )

        logger.info("Analyzing reviews for product 2")
        product2.pros, product2.cons = self.review_analyzer.analyze_product_reviews(
            product2
        )

        # Compare products
        logger.info("Comparing products")
        comparison_result = self.comparison_engine.compare_products(product1, product2)

        # Save to cache
        self._save_to_cache(url1, url2, comparison_result)

        return comparison_result

    def _generate_cache_key(self, url1: str, url2: str) -> str:
        """Generate a cache key for the URL pair"""
        sorted_urls = sorted([url1, url2])

        import hashlib

        hash_object = hashlib.md5(f"{sorted_urls[0]}|{sorted_urls[1]}".encode())
        return hash_object.hexdigest()

    def _check_cache(self, url1: str, url2: str) -> Optional[Dict[str, Any]]:
        """Check if a comparison result is cached"""
        cache_key = self._generate_cache_key(url1, url2)
        cache_path = os.path.join(self.cache_dir, f"{cache_key}.json")

        if os.path.exists(cache_path):
            try:
                modification_time = os.path.getmtime(cache_path)
                if time.time() - modification_time < 86400:  # 24h
                    with open(cache_path, "r", encoding="utf-8") as f:
                        return json.load(f)
            except Exception as e:
                logger.error(f"Error reading cache: {str(e)}")

        return None

    def _save_to_cache(self, url1: str, url2: str, result: Dict[str, Any]) -> None:
        """Save comparison result to cache"""
        cache_key = self._generate_cache_key(url1, url2)
        cache_path = os.path.join(self.cache_dir, f"{cache_key}.json")

        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving to cache: {str(e)}")