from __future__ import annotations

import logging
import os
import random
import time
from abc import ABC, abstractmethod
from typing import Optional

import requests
from bs4 import BeautifulSoup
try:
    from fake_useragent import UserAgent
except Exception:
    UserAgent = None  # fallback if library breaks

from models.product import Product

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    def __init__(self):
        self.session = requests.Session()
        self._init_user_agent()
        self.setup_session()

    def _init_user_agent(self):
        # Safe UA initialization with fallback (fake_useragent often fails behind firewalls)
        self.random_user_agent = None
        fallback_uas = [
            # Modern Chrome on Windows/macOS/Linux fallbacks
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/16.5 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
        ]
        try:
            if os.getenv("ROTATE_USER_AGENTS", "True").lower() == "true" and UserAgent:
                ua = UserAgent()
                self.random_user_agent = ua.random
        except Exception as e:
            logger.warning(f"fake_useragent failed, using fallback UA: {e}")

        if not self.random_user_agent:
            self.random_user_agent = random.choice(fallback_uas)

    def setup_session(self):
        self.session.headers.update({
            "User-Agent": self.random_user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "Referer": "https://www.google.com/",
        })
        if os.getenv("USE_PROXY", "False").lower() == "true":
            proxy_url = os.getenv("PROXY_URL", "")
            if proxy_url:
                self.session.proxies = {"http": proxy_url, "https": proxy_url}

        # Be nice to servers
        self.min_delay = float(os.getenv("MIN_DELAY", "1"))
        self.max_delay = float(os.getenv("MAX_DELAY", "3"))

    def get_page(self, url: str) -> Optional[BeautifulSoup]:
        try:
            time.sleep(random.uniform(self.min_delay, self.max_delay))
            resp = self.session.get(url, timeout=30, allow_redirects=True)
            if resp.status_code != 200:
                logger.error(f"HTTP {resp.status_code} for {url}")
                return None
            text = resp.text or ""
            lower = text.lower()
            if "captcha" in lower or "access denied" in lower or "bot detection" in lower:
                logger.error("Blocked by bot protection or CAPTCHA")
                return None
            return BeautifulSoup(text, "lxml")
        except Exception as e:
            logger.error(f"Request error for {url}: {e}")
            return None

    def extract_text(self, element) -> str:
        return element.get_text(strip=True) if element else ""

    @abstractmethod
    def extract_product_info(self, url: str) -> Optional[Product]:
        ...

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        ...