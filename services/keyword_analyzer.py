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
        Extract keywords using specified method.
    
        Args:
            text (str): Text to analyze
            method (str): "traditional" or "chat" or "combined"
            openai_client: OpenAI client for chat method
        
        Returns:
            List[str]: Extracted keywords
        """
        try:
            # Mode-specific context and focus areas
            mode_context = {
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
                        "executive summary", "market analysis", "industry trends",
                        "data insights", "key findings", "recommendations",
                        "implementation plan", "risk analysis"
                    ],
                    "emphasis": "comprehensive reporting and analysis"
                },
                "life-coach": {
                    "focus_areas": [
                        "personal growth", "goal setting", "motivation",
                        "accountability", "time management", "priorities",
                        "challenges", "development", "self-improvement"
                    ],
                    "emphasis": "personal development and growth strategies"
                },
                "psychologist": {
                    "focus_areas": [
                        "therapy approaches", "emotional patterns", "behavioral changes",
                        "cognitive processes", "trauma", "mental health",
                        "coping strategies", "treatment plans"
                    ],
                    "emphasis": "psychological analysis and therapeutic approaches"
                },
                "emotion_strategy": {
                    "focus_areas": [
                        "emotional mapping", "triggers", "narrative design",
                        "stakeholder engagement", "emotional intelligence",
                        "persuasion", "cultural sensitivity"
                    ],
                    "emphasis": "emotional impact and engagement strategies"
                },
                "ethical_dilemma": {
                    "focus_areas": [
                        "ethical frameworks", "stakeholder impact", "moral principles",
                        "cultural context", "legal requirements", "mitigation",
                        "transparency", "decision-making"
                    ],
                    "emphasis": "ethical analysis and resolution strategies"
                },
                "roleplay": {
                    "focus_areas": [
                        "persona development", "scenario design", "interaction patterns",
                        "behavioral feedback", "skill development", "simulation",
                        "decision points"
                    ],
                    "emphasis": "role-playing and simulation design"
                },
                "health_counsel": {
                    "focus_areas": [
                        "physical health", "mental wellness", "preventative care",
                        "lifestyle changes", "health risks", "wellness planning",
                        "holistic approach"
                    ],
                    "emphasis": "health and wellness guidance"
                },
                "conflict_resolution": {
                    "focus_areas": [
                        "root causes", "stakeholder perspectives", "communication patterns",
                        "resolution strategies", "relationship building", "mediation",
                        "conflict dynamics"
                    ],
                    "emphasis": "conflict analysis and resolution"
                }
            }

            # Input validation
            if not text or not text.strip():
                return []
            
            if method not in ["traditional", "chat", "combined"]:
                self.logger.warning(f"Invalid method '{method}', falling back to traditional")
                method = "traditional"
            
            current_mode_context = mode_context.get(mode, {})  # Use the local variable instead of self.mode_context

            if method == "chat" and openai_client:
                return self._extract_chat_keywords(text, openai_client, current_mode_context)
            elif method == "combined" and openai_client:
                chat_keywords = self._extract_chat_keywords(text, openai_client, current_mode_context)
                trad_keywords = self._extract_traditional_keywords(text, current_mode_context)
                return self._merge_keywords(chat_keywords, trad_keywords)
        
            return self._extract_traditional_keywords(text, current_mode_context)
            
        except Exception as e:
            self.logger.error(f"Keyword extraction error: {str(e)}")
            return self._extract_traditional_keywords(text, {})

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