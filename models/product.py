from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import json

@dataclass
class ProductSpecification:
    """Class for storing product specifications"""
    name: str
    value: str
    
    def __repr__(self) -> str:
        return f"{self.name}: {self.value}"

@dataclass
class ProductReview:
    """Class for storing product review information"""
    reviewer_name: str = "Anonymous"
    rating: float = 0.0
    title: str = ""
    content: str = ""
    date: str = ""
    helpful_count: int = 0
    verified_purchase: bool = False
    
    def __repr__(self) -> str:
        return f"{self.rating}★ | {self.title} - {self.content[:50]}..."

@dataclass
class Product:
    """Class for storing product information"""
    url: str
    source: str  # 'amazon', 'flipkart', etc.
    
    # Basic information
    title: str = ""
    price: float = 0.0
    original_price: float = 0.0
    discount_percentage: float = 0.0
    currency: str = ""
    availability: bool = True
    
    # Ratings
    rating: float = 0.0
    rating_count: int = 0
    
    # Media
    image_urls: List[str] = field(default_factory=list)
    main_image_url: str = ""
    
    # Details
    description: str = ""
    highlights: List[str] = field(default_factory=list)
    specifications: List[ProductSpecification] = field(default_factory=list)
    features: List[str] = field(default_factory=list)
    
    # Reviews
    reviews: List[ProductReview] = field(default_factory=list)
    
    # Additional information
    brand: str = ""
    model: str = ""
    category: List[str] = field(default_factory=list)
    
    # Analysis results (to be filled by analyzer)
    pros: List[str] = field(default_factory=list)
    cons: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert product to dictionary"""
        return {
            "url": self.url,
            "source": self.source,
            "title": self.title,
            "price": self.price,
            "original_price": self.original_price,
            "discount_percentage": self.discount_percentage,
            "currency": self.currency,
            "availability": self.availability,
            "rating": self.rating,
            "rating_count": self.rating_count,
            "image_urls": self.image_urls,
            "main_image_url": self.main_image_url,
            "description": self.description,
            "highlights": self.highlights,
            "specifications": [{"name": spec.name, "value": spec.value} for spec in self.specifications],
            "features": self.features,
            "reviews": [
                {
                    "reviewer_name": r.reviewer_name,
                    "rating": r.rating,
                    "title": r.title,
                    "content": r.content,
                    "date": r.date,
                    "helpful_count": r.helpful_count,
                    "verified_purchase": r.verified_purchase
                }
                for r in self.reviews
            ],
            "brand": self.brand,
            "model": self.model,
            "category": self.category,
            "pros": self.pros,
            "cons": self.cons
        }
    
    def to_json(self) -> str:
        """Convert product to JSON string"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
    
    def get_spec_value(self, spec_name: str) -> Optional[str]:
        """Get specification value by name"""
        for spec in self.specifications:
            if spec.name.lower() == spec_name.lower():
                return spec.value
        return None
    
    def __repr__(self) -> str:
        return f"Product({self.title}, {self.price} {self.currency}, {self.rating}★)"