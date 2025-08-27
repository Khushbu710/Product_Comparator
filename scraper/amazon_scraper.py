from __future__ import annotations

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from models.product import Product, ProductSpecification, ProductReview
from scraper.base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class AmazonScraper(BaseScraper):
    """Scraper for Amazon product pages"""

    def can_handle(self, url: str) -> bool:
        return "amazon." in url.lower()

    def extract_product_info(self, url: str) -> Optional[Product]:
        soup = self.get_page(url)
        if not soup:
            logger.error("Amazon: failed to fetch page soup")
            return None

        product = Product(url=url, source="amazon")

        try:
            self._extract_title(soup, product)
            self._extract_price(soup, product)
            self._extract_rating(soup, product)
            self._extract_images(soup, product)
            self._extract_availability(soup, product)
            self._extract_description(soup, product)
            self._extract_features(soup, product)
            self._extract_specifications(soup, product)
            self._extract_brand_model(soup, product)
            self._extract_reviews(soup, product)
            return product
        except Exception as e:
            logger.exception(f"Amazon: error extracting product info: {e}")
            return None

    def _extract_title(self, soup: BeautifulSoup, product: Product) -> None:
        selectors = ['#productTitle', '.product-title', 'h1.a-size-large', '.a-size-extra-large']
        for sel in selectors:
            el = soup.select_one(sel)
            if el:
                product.title = self.extract_text(el)
                if product.title:
                    break
        if not product.title:
            logger.warning("Amazon: title not found")

    def _extract_price(self, soup: BeautifulSoup, product: Product) -> None:
        price_whole = soup.select_one('.a-price .a-price-whole')
        price_fraction = soup.select_one('.a-price .a-price-fraction')
        if price_whole and price_fraction:
            s = f"{self.extract_text(price_whole)}.{self.extract_text(price_fraction)}"
            try:
                product.price = float(s.replace(',', ''))
            except ValueError:
                pass

        curr = soup.select_one('.a-price-symbol')
        if curr:
            product.currency = self.extract_text(curr)

        original = soup.select_one('.a-text-price .a-offscreen')
        if original:
            original_text = self.extract_text(original)
            num = re.sub(r'[^\d.,]', '', original_text)
            try:
                product.original_price = float(num.replace(',', ''))
                if product.original_price > 0 and product.price > 0:
                    product.discount_percentage = round(
                        ((product.original_price - product.price) / product.original_price) * 100, 2
                    )
            except ValueError:
                pass

    def _extract_rating(self, soup: BeautifulSoup, product: Product) -> None:
        pop = soup.select_one('#acrPopover')
        if pop and pop.has_attr('title'):
            m = re.search(r'(\d+\.\d+|\d+)', pop['title'])
            if m:
                try:
                    product.rating = float(m.group(1))
                except ValueError:
                    pass

        cnt = soup.select_one('#acrCustomerReviewText')
        if cnt:
            m = re.search(r'(\d+(?:,\d+)*)', self.extract_text(cnt))
            if m:
                try:
                    product.rating_count = int(m.group(1).replace(',', ''))
                except ValueError:
                    pass

    def _extract_images(self, soup: BeautifulSoup, product: Product) -> None:
        main = soup.select_one('#landingImage')
        if main and main.has_attr('src'):
            product.main_image_url = main['src']
            product.image_urls.append(main['src'])

        for script in soup.find_all('script'):
            txt = script.get_text(strip=False) or ""
            if 'ImageBlockATF' in txt:
                urls = re.findall(r'https://m\.media-amazon\.com/images/I/[^"]+\.jpg', txt)
                if urls:
                    product.image_urls.extend(urls)
                break

        product.image_urls = list(dict.fromkeys(product.image_urls))

    def _extract_availability(self, soup: BeautifulSoup, product: Product) -> None:
        avail = soup.select_one('#availability')
        if avail:
            product.availability = 'in stock' in self.extract_text(avail).lower()

    def _extract_description(self, soup: BeautifulSoup, product: Product) -> None:
        desc = soup.select_one('#productDescription')
        if desc:
            product.description = self.extract_text(desc)
        if not product.description:
            bullets = soup.select_one('#feature-bullets')
            if bullets:
                product.description = self.extract_text(bullets)

    def _extract_features(self, soup: BeautifulSoup, product: Product) -> None:
        items = soup.select('#feature-bullets li:not(.aok-hidden)')
        for li in items:
            t = self.extract_text(li)
            if t:
                product.features.append(t)

    def _extract_specifications(self, soup: BeautifulSoup, product: Product) -> None:
        for row in soup.select('#productDetails_techSpec_section_1 tr'):
            k = row.select_one('th')
            v = row.select_one('td')
            if k and v:
                name = self.extract_text(k)
                val = self.extract_text(v)
                if name and val:
                    product.specifications.append(ProductSpecification(name, val))

        for row in soup.select('#productDetails_detailBullets_sections1 tr'):
            k = row.select_one('th')
            v = row.select_one('td')
            if k and v:
                name = self.extract_text(k)
                val = self.extract_text(v)
                if name and val:
                    product.specifications.append(ProductSpecification(name, val))

        for li in soup.select('#detailBullets_feature_div li'):
            txt = self.extract_text(li)
            if ':' in txt:
                name, val = [p.strip() for p in txt.split(':', 1)]
                if name and val:
                    product.specifications.append(ProductSpecification(name, val))

    def _extract_brand_model(self, soup: BeautifulSoup, product: Product) -> None:
        brand_el = soup.select_one('#bylineInfo')
        if brand_el:
            text = self.extract_text(brand_el)
            m = re.search(r'Visit the (.*?) Store', text)
            if m:
                product.brand = m.group(1)
        if not product.brand:
            for spec in product.specifications:
                if 'brand' in spec.name.lower():
                    product.brand = spec.value
                    break

        for spec in product.specifications:
            if 'model' in spec.name.lower():
                product.model = spec.value
                break

    def _extract_reviews(self, soup: BeautifulSoup, product: Product, max_reviews: int = 5) -> None:
        reviews = soup.select('#cm-cr-dp-review-list div.review')
        for i, r in enumerate(reviews):
            if i >= max_reviews:
                break
            rv = ProductReview()

            rating = r.select_one('i.review-rating')
            if rating:
                m = re.search(r'(\d+\.\d+|\d+)', self.extract_text(rating))
                if m:
                    try:
                        rv.rating = float(m.group(1))
                    except ValueError:
                        pass

            name = r.select_one('span.a-profile-name')
            if name:
                rv.reviewer_name = self.extract_text(name)

            title = r.select_one('a.review-title span')
            if title:
                rv.title = self.extract_text(title)

            content = r.select_one('span.review-text')
            if content:
                rv.content = self.extract_text(content)

            date = r.select_one('span.review-date')
            if date:
                rv.date = self.extract_text(date)

            helpful = r.select_one('span.cr-vote-text')
            if helpful:
                m = re.search(r'(\d+)', self.extract_text(helpful))
                if m:
                    try:
                        rv.helpful_count = int(m.group(1))
                    except ValueError:
                        pass

            verified = r.select_one('span.a-color-state')
            if verified and 'verified purchase' in self.extract_text(verified).lower():
                rv.verified_purchase = True

            product.reviews.append(rv)