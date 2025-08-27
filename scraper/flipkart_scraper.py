from __future__ import annotations

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from models.product import Product, ProductSpecification, ProductReview
from scraper.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class FlipkartScraper(BaseScraper):
    """Scraper for Flipkart product pages"""

    def can_handle(self, url: str) -> bool:
        return "flipkart." in url.lower()

    def extract_product_info(self, url: str) -> Optional[Product]:
        soup = self.get_page(url)
        if not soup:
            logger.error("Flipkart: failed to fetch page soup")
            return None

        product = Product(url=url, source="flipkart")

        try:
            self._extract_title(soup, product)
            self._extract_price(soup, product)
            self._extract_rating(soup, product)
            self._extract_images(soup, product)
            self._extract_availability(soup, product)
            self._extract_description(soup, product)
            self._extract_highlights(soup, product)
            self._extract_specifications(soup, product)
            self._extract_brand_model(soup, product)
            self._extract_reviews(soup, product)
            return product
        except Exception as e:
            logger.exception(f"Flipkart: error extracting product info: {e}")
            return None

    def _extract_title(self, soup: BeautifulSoup, product: Product) -> None:
        el = soup.select_one('h1 span.B_NuCI')
        if el:
            product.title = self.extract_text(el)
        if not product.title:
            logger.warning("Flipkart: title not found")

    def _extract_price(self, soup: BeautifulSoup, product: Product) -> None:
        price_el = soup.select_one('div._30jeq3._16Jk6d')
        if price_el:
            s = re.sub(r'[^\d.]', '', self.extract_text(price_el))
            try:
                product.price = float(s)
            except ValueError:
                pass
        product.currency = "₹"

        orig_el = soup.select_one('div._3I9_wc')
        if orig_el:
            s = re.sub(r'[^\d.]', '', self.extract_text(orig_el))
            try:
                product.original_price = float(s)
            except ValueError:
                pass

        disc_el = soup.select_one('div._3Ay6Sb')
        if disc_el:
            m = re.search(r'(\d+)%', self.extract_text(disc_el))
            if m:
                try:
                    product.discount_percentage = float(m.group(1))
                except ValueError:
                    pass

    def _extract_rating(self, soup: BeautifulSoup, product: Product) -> None:
        r = soup.select_one('div._3LWZlK')
        if r:
            try:
                product.rating = float(self.extract_text(r))
            except ValueError:
                pass

        c = soup.select_one('span._2_R_DZ')
        if c:
            m = re.search(r'(\d+(?:,\d+)*)', self.extract_text(c))
            if m:
                try:
                    product.rating_count = int(m.group(1).replace(',', ''))
                except ValueError:
                    pass

    def _extract_images(self, soup: BeautifulSoup, product: Product) -> None:
        main = soup.select_one('div._396cs4 img')
        if main and main.has_attr('src'):
            product.main_image_url = main['src']
            product.image_urls.append(main['src'])

        for img in soup.select('div.CXW8mj img'):
            if img.has_attr('src'):
                product.image_urls.append(img['src'])

        product.image_urls = list(dict.fromkeys(product.image_urls))

    def _extract_availability(self, soup: BeautifulSoup, product: Product) -> None:
        out = soup.select_one('div._16FRp0')
        product.availability = not bool(out)

    def _extract_description(self, soup: BeautifulSoup, product: Product) -> None:
        el = soup.select_one('div._1mXcCf')
        if el:
            product.description = self.extract_text(el)

    def _extract_highlights(self, soup: BeautifulSoup, product: Product) -> None:
        for li in soup.select('div._2418kt ul li'):
            t = self.extract_text(li)
            if t:
                product.highlights.append(t)

    def _extract_specifications(self, soup: BeautifulSoup, product: Product) -> None:
        for table in soup.select('div._14cfVK'):
            section = self.extract_text(table.select_one('div._2lzn0o'))
            for row in table.select('tr._1s_Smc'):
                cols = row.select('td')
                if len(cols) >= 2:
                    name = self.extract_text(cols[0])
                    val = self.extract_text(cols[1])
                    if section:
                        name = f"{section} - {name}"
                    if name and val:
                        product.specifications.append(ProductSpecification(name, val))

    def _extract_brand_model(self, soup: BeautifulSoup, product: Product) -> None:
        for spec in product.specifications:
            if 'brand' in spec.name.lower():
                product.brand = spec.value
                break
        for spec in product.specifications:
            if 'model' in spec.name.lower():
                product.model = spec.value
                break

    def _extract_reviews(self, soup: BeautifulSoup, product: Product, max_reviews: int = 5) -> None:
        reviews = soup.select('div._27M-vq')
        for i, block in enumerate(reviews):
            if i >= max_reviews:
                break
            rv = ProductReview()

            r = block.select_one('div._3LWZlK')
            if r:
                try:
                    rv.rating = float(self.extract_text(r))
                except ValueError:
                    pass

            title = block.select_one('p._2-N8zT')
            if title:
                rv.title = self.extract_text(title)

            content = block.select_one('div.t-ZTKy')
            if content:
                more = content.select_one('span._1BWGvX')
                if more:
                    more.decompose()
                rv.content = self.extract_text(content)

            name = block.select_one('p._2sc7ZR')
            if name:
                rv.reviewer_name = self.extract_text(name)

            date = block.select_one('p._2mcZGG')
            if date:
                rv.date = self.extract_text(date)

            cert = block.select_one('p._2mcZGG span')
            if cert and 'certified buyer' in self.extract_text(cert).lower():
                rv.verified_purchase = True

            product.reviews.append(rv)