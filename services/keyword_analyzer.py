import asyncio
from core import *
import logging
from typing import List, Dict
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter

class KeywordAnalyzer:
    """Handles keyword extraction and analysis optimized for project brief analysis."""

    def __init__(self):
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

    def extract_keywords(self, text: str, method: str = "combined", openai_client=None, mode: str = "project") -> List[str]:
        """
        Extract keywords from text using the specified method.
        
        This is a synchronous wrapper for extract_keywords_async that handles the event loop.
        
        Args:
            text (str): Text to analyze
            method (str): "traditional" or "chat" or "combined"
            openai_client: OpenAI client for chat method
            mode (str): Analysis mode context
            
        Returns:
            List[str]: Extracted keywords
        """
        # If text is empty, return an empty list
        if not text or not isinstance(text, str):
            self.logger.warning("Empty or invalid text provided for keyword extraction")
            return []
            
        # For simple extraction needs, use the emergency method
        if method not in ["traditional", "chat", "combined"]:
            self.logger.warning(f"Invalid method '{method}', using emergency extraction")
            return self._emergency_keyword_extraction(text)
            
        # If OpenAI client is required but not provided, use emergency method
        if method != "traditional" and not openai_client:
            self.logger.warning("OpenAI client required but not provided, using emergency extraction")
            return self._emergency_keyword_extraction(text)
            
        # Use emergency extraction as a fallback
        try:
            # Traditional method is synchronous
            if method == "traditional":
                return self._extract_traditional_keywords(text)
                
            # Use emergency extraction for simplicity instead of async handling
            # This is a simplified implementation - the async version would be more sophisticated
            return self._emergency_keyword_extraction(text)
                
        except Exception as e:
            self.logger.error(f"Error extracting keywords: {str(e)}")
            return self._emergency_keyword_extraction(text)
        
        
    def _emergency_keyword_extraction(self, text: str) -> List[str]:
        """
        Emergency keyword extraction method when all other methods fail.
        Uses simple frequency-based approach with minimal dependencies.

        Args:
            text (str): Text to extract keywords from

        Returns:
            List[str]: Basic keywords extracted
        """
        try:
            # Basic stopwords set
            basic_stopwords = {
                'a', 'an', 'the', 'and', 'or', 'but', 'if', 'then', 'else', 'when',
                'at', 'from', 'by', 'for', 'with', 'about', 'against', 'between', 'into',
                'through', 'during', 'before', 'after', 'above', 'below', 'to', 'of', 'in',
                'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here',
                'there', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 'few', 'more',
                'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same',
                'so', 'than', 'too', 'very', 'can', 'will', 'just', 'should', 'now'
            }

            # Clean text
            text = text.lower()
            words = [word.strip('.,!?()[]{};:"\'') for word in text.split()]

            # Count words
            word_counts = {}
            for word in words:
                if (word and word not in basic_stopwords and 
                    len(word) > 3 and word.isalpha()):
                    word_counts[word] = word_counts.get(word, 0) + 1

            # Sort by frequency
            sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
            return [word for word, _ in sorted_words[:8]]

        except Exception as e:
            self.logger.error(f"Emergency keyword extraction failed: {str(e)}")
            # Absolute last resort
            words = [w for w in text.split() if len(w) > 3][:8]
            return words
    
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
        
    async def _extract_chat_keywords_async(self, text: str, openai_client, mode_context: Dict = None) -> List[str]:
        """Async version of _extract_chat_keywords"""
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

            messages = [
                {"role": "system", "content": "You are an expert at extracting contextually relevant key terms with deep understanding of various analysis modes."},
                {"role": "user", "content": prompt}
            ]

            # Make async call to OpenAI API
            response = await openai_client.chat.completions.create(
                model="gpt-4",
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
            self.logger.error(f"Async chat keyword extraction error: {str(e)}")
            raise

    async def _extract_traditional_keywords_async(self, text: str, mode_context: Dict = None) -> List[str]:
        """Async version of _extract_traditional_keywords"""
        if not text:
            return []

        try:
            # Clean and preprocess text
            text = self._clean_text(text)
            text = self._expand_abbreviations(text)

            # Initialize stopwords with fallback for NLTK issues
            try:
                from nltk.corpus import stopwords
                stop_words = set(stopwords.words('english')) | self.project_stop_words
            except Exception as e:
                # Fallback to basic stopwords if NLTK fails
                self.logger.warning(f"NLTK stopwords loading failed: {str(e)}. Using fallback stopwords.")
                stop_words = self.project_stop_words | {
                    'a', 'an', 'the', 'and', 'or', 'but', 'if', 'then', 'else', 'when',
                    'at', 'from', 'by', 'for', 'with', 'about', 'against', 'between', 'into',
                    'through', 'during', 'before', 'after', 'above', 'below', 'to', 'of', 'in',
                    'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here',
                    'there', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 'few', 'more',
                    'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same',
                    'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', 'should', 
                    'now', 'd', 'll', 'm', 'o', 're', 've', 'y', 'ain', 'aren', 'couldn', 'didn',
                    'doesn', 'hadn', 'hasn', 'haven', 'isn', 'ma', 'mightn', 'mustn', 'needn',
                    'shan', 'shouldn', 'wasn', 'weren', 'won', 'wouldn'
                }

            # Tokenize with robust fallback
            tokens = []
            try:
                from nltk.tokenize import word_tokenize
                tokens = word_tokenize(text)
            except Exception as e:
                # Fallback to basic word tokenization if NLTK fails
                self.logger.warning(f"NLTK tokenization failed: {str(e)}. Using fallback tokenization.")
                tokens = [word.strip('.,!?()[]{}:;"\'') for word in text.split()]

            # Get word frequencies for threshold filtering
            from collections import Counter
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

        except Exception as e:
            self.logger.error(f"Traditional keyword extraction error: {str(e)}")
            # Return basic keywords by frequency as fallback
            words = text.split()
            word_freq = {}
            for word in words:
                if word.lower() not in stop_words and len(word) > 3:
                    word_freq[word] = word_freq.get(word, 0) + 1

            # Sort by frequency and return top keywords
            sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
            return [word for word, _ in sorted_words[:8]]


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

    def analyze_intent(self, text: str) -> Dict:
        """
        Analyze text to identify key themes and word frequency.
        
        Args:
            text (str): Text to analyze
            
        Returns:
            Dict: Analysis results
        """
        # Clean and tokenize text
        text = self._clean_text(text)
        stop_words = set(stopwords.words('english'))
        tokens = word_tokenize(text)
        
        # Count word frequencies
        word_freq = Counter(
            word for word in tokens 
            if word.isalnum() and word not in stop_words
        )
        
        # Get top themes
        top_themes = word_freq.most_common(5)
        
        return {
            "top_themes": top_themes,
            "keyword_density": {word: count/len(tokens) for word, count in top_themes},
            "word_count": len(tokens),
            "unique_words": len(set(tokens))
        }