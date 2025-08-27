from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import Optional
import time
import logging
import os
from models.product import Product
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class SeleniumScraper:
    """Helper class for scraping using Selenium when requests-based scraping fails"""
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
    
    def initialize_driver(self):
        """Initialize the Selenium WebDriver"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")
                
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Install and use ChromeDriver
            self.driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            
            logger.info("Selenium WebDriver initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Selenium WebDriver: {str(e)}")
            return False
    
    def get_page_content(self, url: str) -> Optional[BeautifulSoup]:
        """Get page content using Selenium"""
        if not self.driver and not self.initialize_driver():
            return None
        
        try:
            # Visit the URL
            self.driver.get(url)
            
            # Wait for the page to load
            time.sleep(5)
            
            # Wait for a common element to ensure page is loaded
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Get the page source
            page_source = self.driver.page_source
            
            # Parse with BeautifulSoup
            return BeautifulSoup(page_source, 'lxml')
            
        except Exception as e:
            logger.error(f"Selenium scraping error for {url}: {str(e)}")
            return None
    
    def close(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("Selenium WebDriver closed")