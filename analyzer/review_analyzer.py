import re
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.sentiment import SentimentIntensityAnalyzer
from typing import Dict, List, Tuple
import logging
from models.product import Product, ProductReview

logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
    nltk.data.find('sentiment/vader_lexicon')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')
    nltk.download('vader_lexicon')

class ReviewAnalyzer:
    """Analyzes product reviews to extract pros and cons"""
    
    def __init__(self):
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.stop_words = set(stopwords.words('english'))
        
        # Common positive and negative words in product reviews
        self.positive_keywords = {
            'good', 'great', 'excellent', 'amazing', 'awesome', 'fantastic',
            'wonderful', 'perfect', 'best', 'love', 'impressed', 'happy',
            'satisfied', 'quality', 'recommend', 'worth', 'reliable', 'durable',
            'easy', 'fast', 'convenient', 'efficient', 'beautiful', 'sturdy'
        }
        
        self.negative_keywords = {
            'bad', 'poor', 'terrible', 'awful', 'horrible', 'disappointing',
            'worst', 'cheap', 'hate', 'disappointed', 'break', 'broken', 'issue',
            'problem', 'defect', 'fail', 'difficult', 'slow', 'expensive',
            'overpriced', 'complicated', 'bulky', 'noisy', 'weak'
        }
    
    def analyze_product_reviews(self, product: Product) -> Tuple[List[str], List[str]]:
        """Analyze product reviews to extract pros and cons"""
        if not product.reviews:
            return [], []
        
        # Collect all review texts for analysis
        review_texts = [review.content for review in product.reviews if review.content]
        
        # Extract key phrases from reviews
        positive_phrases, negative_phrases = self._extract_key_phrases(review_texts)
        
        # Add product features as context (if available)
        feature_context = {}
        for spec in product.specifications:
            feature_name = spec.name.lower()
            feature_context[feature_name] = spec.value
        
        # Format and clean the pros and cons
        pros = self._format_key_points(positive_phrases)
        cons = self._format_key_points(negative_phrases)
        
        return pros, cons
    
    def _extract_key_phrases(self, texts: List[str]) -> Tuple[List[str], List[str]]:
        """Extract positive and negative phrases from review texts"""
        positive_phrases = []
        negative_phrases = []
        
        for text in texts:
            # Break down into sentences
            sentences = sent_tokenize(text)
            
            for sentence in sentences:
                sentiment_scores = self.sentiment_analyzer.polarity_scores(sentence)
                
                # Check if sentence contains known positive/negative keywords
                contains_positive = any(word in sentence.lower() for word in self.positive_keywords)
                contains_negative = any(word in sentence.lower() for word in self.negative_keywords)
                
                # Classify based on sentiment score and keywords
                if sentiment_scores['compound'] > 0.3 or contains_positive:
                    positive_phrases.append(self._clean_phrase(sentence))
                elif sentiment_scores['compound'] < -0.3 or contains_negative:
                    negative_phrases.append(self._clean_phrase(sentence))
        
        # Remove duplicates and similar phrases
        positive_phrases = self._deduplicate_phrases(positive_phrases)
        negative_phrases = self._deduplicate_phrases(negative_phrases)
        
        return positive_phrases, negative_phrases
    
    def _clean_phrase(self, phrase: str) -> str:
        """Clean and normalize a phrase"""
        # Remove extra spaces and unwanted characters
        cleaned = re.sub(r'\s+', ' ', phrase)
        cleaned = cleaned.strip()
        
        # If phrase is too long, try to shorten it
        if len(cleaned) > 100:
            words = word_tokenize(cleaned)
            if len(words) > 15:
                cleaned = ' '.join(words[:15]) + '...'
        
        return cleaned
    
    def _deduplicate_phrases(self, phrases: List[str]) -> List[str]:
        """Remove duplicate and very similar phrases"""
        if not phrases:
            return []
        
        # Sort phrases by length (shortest first)
        sorted_phrases = sorted(phrases, key=len)
        
        # Keep track of unique phrases
        unique_phrases = [sorted_phrases[0]]
        
        for phrase in sorted_phrases[1:]:
            phrase_lower = phrase.lower()
            
            # Check if this phrase is a duplicate or subset of an existing phrase
            is_duplicate = False
            for existing in unique_phrases:
                if phrase_lower in existing.lower() or existing.lower() in phrase_lower:
                    # If the new phrase is longer, replace the existing one
                    if len(phrase) > len(existing) and existing.lower() in phrase_lower:
                        unique_phrases.remove(existing)
                        unique_phrases.append(phrase)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_phrases.append(phrase)
        
        # Limit to top phrases
        return unique_phrases[:7]  # Return up to 7 unique phrases
    
    def _format_key_points(self, phrases: List[str]) -> List[str]:
        """Format phrases into clear key points"""
        key_points = []
        
        for phrase in phrases:
            # Remove periods at the end
            point = phrase.rstrip('.')
            
            # Capitalize first letter
            if point:
                point = point[0].upper() + point[1:]
                
                # Add to list if not empty and not too short
                if len(point) > 5:
                    key_points.append(point)
        
        return key_points