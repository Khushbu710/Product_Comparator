from typing import Dict, List, Any, Optional, Tuple
import logging
import re
from models.product import Product, ProductSpecification
from analyzer.review_analyzer import ReviewAnalyzer

logger = logging.getLogger(__name__)

class ComparisonEngine:
    """Engine to compare two products and generate insights"""
    
    def __init__(self):
        self.review_analyzer = ReviewAnalyzer()
    
    def compare_products(self, product1: Product, product2: Product) -> Dict[str, Any]:
        """Compare two products and return comparison data"""
        if not product1 or not product2:
            logger.error("Cannot compare: one or both products are None")
            return {"error": "One or both products could not be loaded"}
        
        # Extract pros and cons if not already available
        if not product1.pros or not product1.cons:
            product1.pros, product1.cons = self.review_analyzer.analyze_product_reviews(product1)
        
        if not product2.pros or not product2.cons:
            product2.pros, product2.cons = self.review_analyzer.analyze_product_reviews(product2)
        
        # Create comparison data structure
        comparison = {
            "products": [
                self._get_product_summary(product1),
                self._get_product_summary(product2)
            ],
            "comparison_table": self._generate_comparison_table(product1, product2),
            "price_comparison": self._compare_prices(product1, product2),
            "rating_comparison": self._compare_ratings(product1, product2),
            "pros_cons": {
                "product1": {
                    "pros": product1.pros,
                    "cons": product1.cons
                },
                "product2": {
                    "pros": product2.pros,
                    "cons": product2.cons
                }
            },
            "recommendation": self._generate_recommendation(product1, product2)
        }
        
        return comparison
    
    def _get_product_summary(self, product: Product) -> Dict[str, Any]:
        """Get a summary of the product"""
        return {
            "title": product.title,
            "brand": product.brand,
            "model": product.model,
            "price": product.price,
            "currency": product.currency,
            "rating": product.rating,
            "rating_count": product.rating_count,
            "image_url": product.main_image_url,
            "url": product.url
        }
    
    def _generate_comparison_table(self, product1: Product, product2: Product) -> List[Dict[str, str]]:
        """Generate a comparison table of specifications"""
        # Merge specifications from both products
        all_spec_names = set()
        
        for spec in product1.specifications:
            all_spec_names.add(spec.name.lower())
        
        for spec in product2.specifications:
            all_spec_names.add(spec.name.lower())
        
        # Build comparison rows
        comparison_rows = []
        
        for spec_name in sorted(all_spec_names):
            # Find the actual spec with this name (preserving original case)
            spec1_value = "Not specified"
            spec2_value = "Not specified"
            
            for spec in product1.specifications:
                if spec.name.lower() == spec_name:
                    spec1_value = spec.value
                    spec_display_name = spec.name
                    break
            
            for spec in product2.specifications:
                if spec.name.lower() == spec_name:
                    spec2_value = spec.value
                    spec_display_name = spec.name
                    break
            
            # Skip if both values are "Not specified"
            if spec1_value == "Not specified" and spec2_value == "Not specified":
                continue
            
            comparison_rows.append({
                "spec": spec_display_name,
                "product1_value": spec1_value,
                "product2_value": spec2_value,
                "winner": self._determine_spec_winner(spec_name, spec1_value, spec2_value)
            })
        
        return comparison_rows
    
    def _determine_spec_winner(self, spec_name: str, value1: str, value2: str) -> str:
        """Determine which product has the better specification"""
        # If either value is "Not specified", the other wins
        if value1 == "Not specified":
            return "product2"
        if value2 == "Not specified":
            return "product1"
        
        # For numeric comparisons (higher is better)
        higher_is_better = ["ram", "memory", "storage", "battery", "capacity", 
                          "resolution", "megapixel", "mp", "processor", "core", 
                          "frequency", "ghz", "mhz", "size", "inch", "watts"]
        
        # For numeric comparisons (lower is better)
        lower_is_better = ["weight", "thickness", "response time", "latency", "price"]
        
        # Try to extract numeric values
        spec_name_lower = spec_name.lower()
        
        # Determine if higher or lower is better for this spec
        is_higher_better = any(keyword in spec_name_lower for keyword in higher_is_better)
        is_lower_better = any(keyword in spec_name_lower for keyword in lower_is_better)
        
        if is_higher_better or is_lower_better:
            # Extract numbers from values
            num1 = self._extract_number(value1)
            num2 = self._extract_number(value2)
            
            if num1 is not None and num2 is not None:
                if num1 == num2:
                    return "equal"
                
                if is_higher_better:
                    return "product1" if num1 > num2 else "product2"
                else:  # lower is better
                    return "product1" if num1 < num2 else "product2"
        
        # If values are identical
        if value1 == value2:
            return "equal"
        
        # Can't determine a winner
        return "unknown"
    
    def _extract_number(self, text: str) -> Optional[float]:
        """Extract a numeric value from text"""
        # Remove commas in numbers
        text = text.replace(',', '')
        
        # Look for numbers in the text
        matches = re.findall(r'(\d+\.?\d*)', text)
        if matches:
            try:
                return float(matches[0])
            except ValueError:
                pass
        return None
    
    def _compare_prices(self, product1: Product, product2: Product) -> Dict[str, Any]:
        """Compare prices between the two products"""
        if product1.price <= 0 or product2.price <= 0:
            return {"comparable": False, "message": "Price information not available for one or both products"}
        
        # Check if currencies match
        if product1.currency != product2.currency:
            return {
                "comparable": False, 
                "message": f"Different currencies: {product1.currency} vs {product2.currency}"
            }
        
        price_diff = abs(product1.price - product2.price)
        price_diff_percentage = (price_diff / min(product1.price, product2.price)) * 100
        
        cheaper_product = "product1" if product1.price < product2.price else "product2"
        if product1.price == product2.price:
            cheaper_product = "equal"
        
        return {
            "comparable": True,
            "product1_price": product1.price,
            "product2_price": product2.price,
            "currency": product1.currency,
            "difference": price_diff,
            "difference_percentage": round(price_diff_percentage, 2),
            "cheaper_product": cheaper_product
        }
    
    def _compare_ratings(self, product1: Product, product2: Product) -> Dict[str, Any]:
        """Compare ratings between the two products"""
        if product1.rating <= 0 or product2.rating <= 0:
            return {"comparable": False, "message": "Rating information not available for one or both products"}
        
        rating_diff = abs(product1.rating - product2.rating)
        
        better_rated = "product1" if product1.rating > product2.rating else "product2"
        if product1.rating == product2.rating:
            better_rated = "equal"
        
        return {
            "comparable": True,
            "product1_rating": product1.rating,
            "product1_rating_count": product1.rating_count,
            "product2_rating": product2.rating,
            "product2_rating_count": product2.rating_count,
            "difference": round(rating_diff, 2),
            "better_rated": better_rated
        }
    
    def _generate_recommendation(self, product1: Product, product2: Product) -> Dict[str, Any]:
        """Generate a final recommendation based on comparisons"""
        # Start with scores of 0 for each product
        score1 = 0
        score2 = 0
        
        # Price comparison (lower price gets +1)
        if product1.price > 0 and product2.price > 0:
            if product1.price < product2.price:
                score1 += 1
            elif product2.price < product1.price:
                score2 += 1
        
        # Rating comparison (higher rating gets +1)
        if product1.rating > 0 and product2.rating > 0:
            if product1.rating > product2.rating:
                score1 += 1
            elif product2.rating > product1.rating:
                score2 += 1
        
        # More reviews is usually better (+1)
        if product1.rating_count > product2.rating_count:
            score1 += 0.5
        elif product2.rating_count > product1.rating_count:
            score2 += 0.5
        
        # More pros than cons is good (+0.5 for each pro, -0.5 for each con)
        score1 += len(product1.pros) * 0.5 - len(product1.cons) * 0.5
        score2 += len(product2.pros) * 0.5 - len(product2.cons) * 0.5
        
        # Calculate winner
        if score1 > score2:
            winner = "product1"
            reason = "Overall better rating, features, and value for money."
        elif score2 > score1:
            winner = "product2"
            reason = "Overall better rating, features, and value for money."
        else:
            winner = "equal"
            reason = "Both products are equally matched in terms of features and value."
        
        # Add specific reasons based on price and ratings
        price_comparison = self._compare_prices(product1, product2)
        if price_comparison.get("comparable", False):
            if price_comparison["cheaper_product"] == "product1":
                if winner == "product1":
                    reason = f"Product 1 offers better value for money at a lower price " \
                             f"({price_comparison['difference_percentage']}% cheaper)."
                elif winner == "product2":
                    reason = f"Although Product 2 is more expensive by " \
                             f"{price_comparison['difference_percentage']}%, it offers superior features and quality."
            elif price_comparison["cheaper_product"] == "product2":
                if winner == "product2":
                    reason = f"Product 2 offers better value for money at a lower price " \
                             f"({price_comparison['difference_percentage']}% cheaper)."
                elif winner == "product1":
                    reason = f"Although Product 1 is more expensive by " \
                             f"{price_comparison['difference_percentage']}%, it offers superior features and quality."
        
        # Format the recommendation
        product1_name = product1.title[:50] + ('...' if len(product1.title) > 50 else '')
        product2_name = product2.title[:50] + ('...' if len(product2.title) > 50 else '')
        
        recommendation = {
            "winner": winner,
            "reason": reason,
            "product1_name": product1_name,
            "product2_name": product2_name,
            "product1_score": round(score1, 1),
            "product2_score": round(score2, 1)
        }
        
        return recommendation