"""
Module: keyword_analyzer.py

Overview:
This module defines the KeywordAnalyzer class, which is designed for extracting and analyzing key phrases from text in various contexts such as project briefs, business analysis, negotiation, and more.

Key functionalities include:
- Initialization with business and project-specific patterns for keyword extraction, including categories like industry, technology, metrics, operations, and product.
- Multiple keyword extraction methods:
   * Traditional method: Uses NLTK for tokenization, stopword filtering, and frequency-based keyword scoring with additional business-pattern based boosting.
   * Chat-based method: Leverages an external OpenAI API (if provided) to extract contextually relevant keywords based on a custom prompt.
   * Combined method: Merges results from the traditional and chat-based methods with a custom overlap-based strategy to return exactly 8 keywords.
- Helper functions for text preprocessing:
   * _clean_text: Cleans and normalizes the text by removing punctuation and converting to lowercase.
   * _expand_abbreviations: Expands common abbreviations using predefined relationships.
   * _calculate_score: Computes a score for candidate keywords, boosting terms relevant to specific business domains.
- Intent Analysis: The analyze_intent method provides insights such as top themes, keyword density, word count, and a count of unique words.
- Utilizes Python libraries such as NLTK for text processing and logging for error handling.

Usage of this module is optimized for analyzing project briefs and similar documents, where extracting contextually significant keywords and themes is critical for downstream analysis.
"""

from core import *
import logging
from typing import List, Dict, Any, Optional
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter
import re
import nltk
from nltk.stem import WordNetLemmatizer
import string
import random
import json

# Import PromptManager for prompt optimization
from services.prompt_manager import PromptManager, PromptConfig

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet')

class KeywordAnalyzer:
    """Analyzes text to extract keywords and patterns"""

    def __init__(self, prompt_manager: Optional[PromptManager] = None):
        # Business and project-relevant patterns
        self.logger = logging.getLogger(__name__)
        self.business_patterns = {
            'industry': [
                'market', 'industry', 'sector', 'business', 'enterprise',
                'vertical', 'niche', 'segment', 'domain', 'field',
                'commercial', 'corporate', 'trade', 'startup', 'company'
            ],
            'technology': [
                'software', 'platform', 'system', 'application', 'technology',
                'api', 'cloud', 'database', 'interface', 'infrastructure',
                'framework', 'architecture', 'integration', 'automation', 'deployment',
                'backend', 'frontend', 'fullstack', 'mobile', 'web',
                'ai', 'ml', 'algorithm', 'analytics', 'data',
                'saas', 'paas', 'iaas', 'microservices', 'serverless'
            ],
            'metrics': [
                'revenue', 'growth', 'profit', 'sales', 'performance',
                'roi', 'margin', 'conversion', 'retention', 'churn',
                'arpu', 'cac', 'ltv', 'mrr', 'arr',
                'burn rate', 'runway', 'valuation', 'equity', 'funding'
            ],
            'operations': [
                'operations', 'process', 'workflow', 'logistics', 'supply chain',
                'inventory', 'procurement', 'distribution', 'fulfillment', 'delivery',
                'quality', 'compliance', 'standards', 'certification', 'audit'
            ],
            'product': [
                'product', 'service', 'solution', 'offering', 'portfolio',
                'feature', 'functionality', 'capability', 'specification', 'requirement',
                'usability', 'ux', 'ui', 'design', 'experience'
            ]
        }

        # Word relationships for better context understanding
        self.word_relationships = {
            'equivalents': {
                'app': ['application', 'software', 'platform'],
                'ai': ['artificial intelligence', 'machine learning', 'deep learning'],
                'ui': ['user interface', 'frontend', 'design'],
                'ux': ['user experience', 'usability', 'interface'],
                'api': ['interface', 'integration', 'endpoint'],
                'crm': ['customer relationship management', 'sales', 'customer']
            }
        }

        # Project-specific stop words
        self.project_stop_words = {
            'need', 'want', 'look', 'looking', 'searching',
            'find', 'help', 'please', 'would', 'like',
            'current', 'currently', 'existing', 'new',
            'development', 'develop', 'create', 'implementation',
            'get', 'getting', 'make', 'making', 'do',
            'doing', 'use', 'using', 'utilize', 'utilizing'
        }
        
        # Context score multipliers
        self.context_multipliers = {
            'industry': 1.5,
            'technology': 1.4,
            'metrics': 1.3,
            'operations': 1.2,
            'product': 1.2
        }

        # Initialize or use provided PromptManager
        if prompt_manager:
            self.prompt_manager = prompt_manager
        else:
            prompt_config = PromptConfig(
                max_length=15000,  # Lower limit for keyword extraction
                max_tokens=5000,   # Lower token limit for keyword extraction
                model_name="gpt-4",  # Default to GPT-4 for keyword extraction
                truncation_strategy="smart"
            )
            self.prompt_manager = PromptManager(config=prompt_config)

    def extract_keywords(self, text: str, method: str = "combined", openai_client=None, mode: str = "project") -> List[str]:
        """
        Extract keywords using specified method.
    
        Args:
            text (str): Text to analyze
            method (str): "traditional" or "chat" or "combined"
            openai_client: OpenAI client for chat method
        
        Returns:
            List[str]: Extracted keywords
        """
        try:
            # Check if text is too long and optimize if needed
            token_count = self.prompt_manager.count_tokens(text)
            if token_count > 4000:  # If text is very large
                logging.info(f"Text for keyword extraction is large: {token_count} tokens. Optimizing...")
                
                # Create context with mode-specific information
                mode_context = self._get_mode_context(mode)
                
                # Optimize text for keyword extraction
                optimized_text = self.prompt_manager.optimize_prompt(
                    text, 
                    context={
                        'focus_areas': mode_context.get('focus_areas', []),
                        'max_tokens': 4000  # Limit to 4000 tokens for keyword extraction
                    }
                )
                
                logging.info(f"Text optimized for keyword extraction: {self.prompt_manager.count_tokens(optimized_text)} tokens")
                
                # Use the optimized text for keyword extraction
                text = optimized_text
            
            # Mode-specific context and focus areas
            mode_context = self._get_mode_context(mode)
            
            if method == "traditional":
                return self._extract_traditional_keywords(text, mode_context)
            elif method == "chat":
                if not openai_client:
                    logging.warning("OpenAI client not provided for chat method, falling back to traditional")
                    return self._extract_traditional_keywords(text, mode_context)
                return self._extract_chat_keywords(text, openai_client, mode_context)
            elif method == "combined":
                if not openai_client:
                    logging.warning("OpenAI client not provided for combined method, using traditional only")
                    return self._extract_traditional_keywords(text, mode_context)
                
                chat_keywords = self._extract_chat_keywords(text, openai_client, mode_context)
                trad_keywords = self._extract_traditional_keywords(text, mode_context)
                
                return self._merge_keywords(chat_keywords, trad_keywords)
            else:
                logging.warning(f"Unknown method '{method}', falling back to traditional")
                return self._extract_traditional_keywords(text, mode_context)
        except Exception as e:
            logging.error(f"Error extracting keywords: {e}")
            # Fallback to simple extraction in case of errors
            words = [w for w in text.split() if len(w) > 3 and w.lower() not in stopwords.words('english')]
            return list(set([w.lower() for w in sorted(words, key=lambda x: words.count(x), reverse=True)[:10]]))
    
    def _get_mode_context(self, mode: str) -> Dict:
        """Helper method to get mode-specific context"""
        return {
            "project": {
                "focus_areas": [
                    "market potential", "competitive landscape", "financial viability",
                    "resource requirements", "risk assessment", "implementation",
                    "success factors", "metrics", "business opportunity"
                ],
                "emphasis": "business opportunity analysis and strategic planning"
            },
            "negotiation": {
                "focus_areas": [
                    "stakeholder interests", "bargaining power", "value creation",
                    "BATNA", "deal structure", "negotiation strategy", "leverage",
                    "interests", "positions", "relationships"
                ],
                "emphasis": "negotiation dynamics and strategic positioning"
            },
            "report": {
                "focus_areas": [
                    "findings", "analysis", "recommendations", "data insights", 
                    "trends", "performance metrics", "comparative analysis", 
                    "forecasting", "impact assessment"
                ],
                "emphasis": "comprehensive reporting and data-driven insights"
            },
            # Default to project if mode not found
        }.get(mode, {
            "focus_areas": [
                "market potential", "competitive landscape", "financial viability",
                "resource requirements", "risk assessment", "implementation strategy" 
            ],
            "emphasis": "general business analysis and strategic planning"
        })

    def _merge_keywords(self, chat_keywords: List[str], trad_keywords: List[str]) -> List[str]:
        """Merge and filter keywords with quality control."""
        if not chat_keywords:
            return trad_keywords[:8]
        if not trad_keywords:
            return chat_keywords[:8]

        # Convert to lowercase for comparison
        chat_lower = [k.lower() for k in chat_keywords]
        trad_lower = [k.lower() for k in trad_keywords]

        # Calculate overlap
        overlap = len(set(chat_lower) & set(trad_lower))
        overlap_ratio = overlap / min(len(chat_lower), len(trad_lower))

        if overlap_ratio >= 0.3:
            # Start with overlapping terms
            final_keywords = [k for k in chat_keywords if k.lower() in trad_lower]
            
            # Add remaining high-confidence terms
            remaining_slots = 8 - len(final_keywords)
            if remaining_slots > 0:
                remaining = [k for k in chat_keywords + trad_keywords 
                           if k.lower() not in [x.lower() for x in final_keywords]]
                final_keywords.extend(remaining[:remaining_slots])
        else:
            # Low overlap - use traditional method
            final_keywords = trad_keywords

        return final_keywords[:8]
        
    def _extract_chat_keywords(self, text: str, openai_client, mode_context: Dict = None) -> List[str]:
        try:
            mode_prompt = ""
            if mode_context:
                mode_prompt = f"""
                Consider this specific context:
                Focus Areas: {', '.join(mode_context.get('focus_areas', []))}
                Analysis Emphasis: {mode_context.get('emphasis', '')}
                
                Additionally consider these business domains:
                {', '.join(pattern for patterns in self.business_patterns.values() for pattern in patterns)}
                """

            prompt = f"""Extract exactly 8 most important keywords or key phrases from this text.
            Each keyword must appear in the original text and be highly relevant.
            
            {mode_prompt}

            Text: <<< {text} >>>

            Rules:
            1. Return exactly 8 keywords/phrases separated by commas
            2. These keywords shall be synthetization of what the Text is about.
            3. Maximum 3 words per phrase.
            4. Focus on terms that align with prompt type and mode.
            5. Exclude generic terms as these keywords are aimed to ENRICH the response for Text!
            6. Use keywords that have highest chance to add value and are not GENERIC.
            """
            
            # Optimize the prompt if needed
            if self.prompt_manager.count_tokens(prompt) > 3000:
                prompt_context = {
                    'focus_areas': mode_context.get('focus_areas', []) if mode_context else []
                }
                prompt = self.prompt_manager.optimize_prompt(prompt, prompt_context)
                logging.info(f"Chat keyword extraction prompt optimized to {self.prompt_manager.count_tokens(prompt)} tokens")

            messages = [
                {"role": "system", "content": "You are an expert at extracting contextually relevant key terms with deep understanding of various analysis modes."},
                {"role": "user", "content": prompt}
            ]

            response = openai_client.chat.completions.create(
                model="gpt-4",  # Fixed typo from gpt-4o
                messages=messages,
                temperature=0.3,
                max_tokens=1000
            )

            keywords_text = response.choices[0].message.content.strip()
            keywords = [k.strip() for k in keywords_text.split(',') if k.strip()]
            
            # Validate against original text
            text_lower = text.lower()
            validated_keywords = []
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    validated_keywords.append(keyword)
                else:
                    self.logger.warning(f"Removed invalid keyword '{keyword}'")

            return validated_keywords[:8]

        except Exception as e:
            self.logger.error(f"Chat keyword extraction error: {str(e)}")
            return []

    def _extract_traditional_keywords(self, text: str, mode_context: Dict = None) -> List[str]:
        if not text:
            return []

        text = self._clean_text(text)
        text = self._expand_abbreviations(text)
        
        stop_words = set(stopwords.words('english')) | self.project_stop_words
        tokens = word_tokenize(text)
        
        # Get word frequencies for threshold filtering
        word_freq = Counter(tokens)
        
        # Process single words with frequency threshold
        single_words = [
            word for word in tokens 
            if (word.isalnum() and 
                word not in stop_words and 
                len(word) > 2 and 
                word_freq[word] >= 2)  # Minimum frequency
        ]
        
        candidates = []
        # Process phrases with improved filtering
        for i in range(len(tokens) - 2):
            if all(t.isalnum() for t in tokens[i:i+3]):
                phrases = [
                    ' '.join(tokens[i:i+2]),
                    ' '.join(tokens[i:i+3])
                ]
                for phrase in phrases:
                    words = phrase.split()
                    if (not any(word in stop_words for word in words) and
                        not all(len(word) <= 2 for word in words)):
                        candidates.append(phrase)
        
        candidates.extend(single_words)
        
        # Score with existing business patterns
        scored_candidates = []
        for candidate in candidates:
            score = self._calculate_score(candidate)
            
            if mode_context:
                # Use existing multipliers
                for pattern_type, patterns in self.business_patterns.items():
                    if any(pattern in candidate.lower() for pattern in patterns):
                        score *= self.context_multipliers.get(pattern_type, 1.0)
                
                # Additional mode-specific scoring
                if any(focus_area in candidate.lower() 
                      for focus_area in mode_context.get('focus_areas', [])):
                    score *= 1.5
            
            scored_candidates.append((candidate, score))
        
        # Filter and deduplicate
        scored_candidates.sort(key=lambda x: x[1], reverse=True)
        unique_keywords = []
        seen = set()
        
        for keyword, score in scored_candidates:
            normalized = keyword.lower()
            if (normalized not in seen and 
                score > 0.1 and  # Minimum score threshold
                not any(normalized in existing.lower() for existing in unique_keywords)):
                seen.add(normalized)
                unique_keywords.append(keyword)
                if len(unique_keywords) >= 8:
                    break
                    
        return unique_keywords

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        # Convert to lowercase and split into words
        words = text.lower().split()
        # Remove punctuation and rejoin
        cleaned = ' '.join(word.strip('.,!?()[]{};:"\'/\\') for word in words)
        return cleaned

    def _expand_abbreviations(self, text: str) -> str:
        """Expand common abbreviations."""
        expanded = text
        for abbr, expansions in self.word_relationships.items():
            if abbr in text.lower():
                expanded = expanded + ' ' + ' '.join(expansions)
        return expanded

    def _calculate_score(self, term: str) -> float:
        """Calculate importance score for a term."""
        score = 1.0
        term = term.lower()
        
        # Check against business patterns
        for pattern_type, patterns in self.business_patterns.items():
            if any(pattern in term for pattern in patterns):
                score *= 1.5
        
        # Boost for technical terms
        technical_indicators = {'api', 'sdk', 'ai', 'ml', 'saas', 'cloud', 'data'}
        if any(indicator in term for indicator in technical_indicators):
            score *= 1.3
        
        # Boost for multi-word terms
        if ' ' in term:
            score *= 1.2
            
        return score

    def analyze_intent(self, text: str, openai_client=None) -> Dict:
        """
        Analyzes the intent and themes of the given text.
        
        Args:
            text (str): The text to analyze
            openai_client: Optional OpenAI client for enhanced analysis
            
        Returns:
            Dict: Analysis results containing:
                - top_themes: List of (theme, count) tuples
                - word_count: Total word count
                - unique_words: Count of unique words
                - keyword_density: Dictionary of keyword frequencies
        """
        try:
            # Clean and preprocess the text
            cleaned_text = self._clean_text(text)
            expanded_text = self._expand_abbreviations(cleaned_text)
            
            # Tokenize and get word frequencies
            tokens = word_tokenize(expanded_text.lower())
            words = [word for word in tokens if word not in stopwords.words('english') 
                    and word not in string.punctuation]
            
            # Calculate basic metrics
            word_count = len(words)
            unique_words = len(set(words))
            
            # Get keyword frequencies
            keyword_freq = Counter(words)
            
            # Extract themes based on available tools
            if openai_client:
                # Use OpenAI for enhanced theme extraction
                try:
                    themes = self._extract_chat_keywords(text, openai_client)
                    theme_counts = [(theme, keyword_freq.get(theme.lower(), 1)) for theme in themes]
                except Exception as e:
                    logging.warning(f"OpenAI theme extraction failed: {str(e)}. Falling back to traditional method.")
                    theme_counts = keyword_freq.most_common(8)
            else:
                # Fallback to traditional keyword extraction
                theme_counts = keyword_freq.most_common(8)
            
            return {
                'top_themes': theme_counts,
                'word_count': word_count,
                'unique_words': unique_words,
                'keyword_density': dict(keyword_freq)
            }
            
        except Exception as e:
            logging.error(f"Error in analyze_intent: {str(e)}")
            # Return minimal analysis in case of error
            return {
                'top_themes': [],
                'word_count': len(text.split()),
                'unique_words': 0,
                'keyword_density': {}
            }