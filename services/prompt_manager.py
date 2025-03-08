import tiktoken
import logging
from typing import Dict, List, Any, Optional, Union, Callable
import re
import json
from dataclasses import dataclass

@dataclass
class PromptConfig:
    """
    Configuration settings for prompt optimization.
    
    Attributes:
        max_length: Maximum character length for prompts
        max_tokens: Maximum token count for prompts
        model_name: Model to use for token counting
        truncation_strategy: Strategy to use when truncating content:
            - "smart": Intelligently truncates content based on relevance and keywords
            - "beginning": Keeps text from the beginning, discards from the end
            - "end": Keeps text from the end, discards from the beginning
        preserve_keywords: Keywords to prioritize during truncation
        enable_summarization: Whether to use summarization
        min_summary_ratio: Minimum ratio for summary (compared to original)
    """
    max_length: int = 20000  # Maximum character length
    max_tokens: int = 8000   # Maximum token count
    model_name: str = "gpt-4o"  # Model to use for token counting
    truncation_strategy: str = "end"  # "smart", "beginning", "end"
    preserve_keywords: List[str] = None  # Keywords to prioritize during truncation
    enable_summarization: bool = True  # Whether to use summarization
    min_summary_ratio: float = 0.3  # Minimum ratio for summary (compared to original)

class PromptManager:
    """
    Service for managing and optimizing prompts to ensure they stay within
    model limits while preserving essential information.
    
    This class handles:
    1. Token counting for different models
    2. Smart truncation of content
    3. Chunking/modular prompting approaches
    4. Intelligent summarization
    5. Content prioritization based on relevance
    
    Truncation Strategies:
    - "smart": Uses contextual relevance to keep the most important content,
               prioritizing paragraphs with keywords and important information.
    - "beginning": Keeps content from the beginning, discarding from the end.
               Useful when introductory content matters most.
    - "end": Keeps content from the end, discarding from the beginning.
               Useful for conversations where recent context matters most.
               
    The truncation strategy can be configured in the PromptConfig.
    When a prompt exceeds the token limit, the system will apply the
    selected strategy to reduce it to a manageable size.
    """
    
    def __init__(self, config: Optional[PromptConfig] = None):
        """Initialize the PromptManager with configuration settings."""
        self.config = config or PromptConfig()
        self.logger = logging.getLogger("PromptManager")
        self._setup_tokenizer()
        
    def _setup_tokenizer(self):
        """Set up the tokenizer based on the configured model."""
        try:
            self.tokenizer = tiktoken.encoding_for_model(self.config.model_name)
        except KeyError:
            self.logger.warning(f"Model {self.config.model_name} not found, using cl100k_base encoding")
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
    
    def count_tokens(self, text: str) -> int:
        """Count the number of tokens in the given text."""
        if not text:
            return 0
        return len(self.tokenizer.encode(text))
    
    def is_within_limits(self, text: str) -> bool:
        """Check if the text is within the configured limits."""
        char_length = len(text)
        token_count = self.count_tokens(text)
        
        return (char_length <= self.config.max_length and 
                token_count <= self.config.max_tokens)
    
    def optimize_prompt(self, text: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Optimize the prompt to ensure it's within limits while preserving
        important information. This is the main entry point for prompt optimization.
        
        Args:
            text: The prompt text to optimize
            context: Optional contextual information to guide optimization
            
        Returns:
            Optimized prompt text
        """
        if self.is_within_limits(text):
            return text
            
        # Apply optimization strategies based on configuration
        optimized_text = text
        
        # Use the specified truncation strategy from config
        if self.config.truncation_strategy == "end":
            # End strategy: Keep content from the end, truncate from beginning
            # We can achieve this by reversing the text, using existing truncation, then reversing back
            token_count = self.count_tokens(text)
            if token_count > self.config.max_tokens:
                # Calculate how many tokens to keep (95% of max)
                tokens_to_keep = int(self.config.max_tokens * 0.95)
                # Get all tokens
                tokens = self.tokenizer.encode(text)
                # Take tokens from the end
                end_tokens = tokens[-tokens_to_keep:] if len(tokens) > tokens_to_keep else tokens
                # Decode back to text
                optimized_text = self.tokenizer.decode(end_tokens)
                # Add indicator that beginning was truncated
                optimized_text = "[beginning content truncated]\n\n" + optimized_text
            
            if self.is_within_limits(optimized_text):
                return optimized_text
        elif self.config.truncation_strategy == "beginning":
            # Use beginning truncation (keeps text from the beginning)
            optimized_text = self.hard_truncate(optimized_text)  # This already keeps the beginning
            if self.is_within_limits(optimized_text):
                return optimized_text
        else:  # "smart" or any other value
            # 1. Try smart truncation first
            optimized_text = self.smart_truncate(optimized_text, context)
            if self.is_within_limits(optimized_text):
                return optimized_text
            
            # 2. If still too long, try more aggressive truncation
            optimized_text = self.hard_truncate(optimized_text)
            if self.is_within_limits(optimized_text):
                return optimized_text
            
        # 3. As a last resort, use summarization if enabled
        if self.config.enable_summarization:
            # In a real implementation, this might call an LLM API for summarization
            optimized_text = self.summarize_content(optimized_text, context)
            
        # 4. If all else fails, force truncation to the max token limit
        # For "end" strategy, use the same approach as above but with exact max_tokens
        if not self.is_within_limits(optimized_text):
            if self.config.truncation_strategy == "end":
                tokens = self.tokenizer.encode(optimized_text)
                end_tokens = tokens[-self.config.max_tokens:] if len(tokens) > self.config.max_tokens else tokens
                optimized_text = self.tokenizer.decode(end_tokens)
            else:
                optimized_text = self.force_truncate_to_token_limit(optimized_text)
            
        return optimized_text
    
    def smart_truncate(self, text: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Intelligently truncate content based on contextual relevance.
        
        Args:
            text: Text to truncate
            context: May contain keywords, focus areas, or other relevance criteria
            
        Returns:
            Truncated text optimized for relevance
        """
        if not context:
            # Default to simpler truncation if no context provided
            return self.truncate_preserving_structure(text)
            
        # Extract keywords from context
        keywords = context.get('keywords', [])
        focus_areas = context.get('focus_areas', [])
        all_important_terms = set(keywords + focus_areas)
        
        # Split text into paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        
        # Score paragraphs based on keyword relevance and position
        scored_paragraphs = []
        for i, para in enumerate(paragraphs):
            # Base score favors earlier paragraphs (introduction, key points)
            position_score = 1.0 - (i / len(paragraphs))
            
            # Keyword relevance score
            keyword_score = 0
            for term in all_important_terms:
                if term.lower() in para.lower():
                    keyword_score += 1
                    
            # Length normalized keyword score
            if len(para.split()) > 0:  # Avoid division by zero
                normalized_keyword_score = keyword_score / len(para.split()) * 10
            else:
                normalized_keyword_score = 0
                
            # Combined score
            total_score = position_score * 0.4 + normalized_keyword_score * 0.6
            scored_paragraphs.append((para, total_score))
            
        # Sort by score in descending order
        scored_paragraphs.sort(key=lambda x: x[1], reverse=True)
        
        # Reconstruct text starting from highest scored paragraphs
        optimized_paragraphs = [p[0] for p in scored_paragraphs]
        
        # Keep adding paragraphs until we reach the token limit
        result_text = ""
        for paragraph in optimized_paragraphs:
            temp_text = result_text + "\n\n" + paragraph if result_text else paragraph
            if self.count_tokens(temp_text) <= self.config.max_tokens * 0.9:  # 90% of limit
                result_text = temp_text
            else:
                break
                
        return result_text
    
    def truncate_preserving_structure(self, text: str) -> str:
        """Truncate text while trying to preserve document structure."""
        # Simplified approach: preserve beginning and end, cut from middle
        token_count = self.count_tokens(text)
        if token_count <= self.config.max_tokens:
            return text
            
        target_tokens = int(self.config.max_tokens * 0.9)  # 90% of max
        
        # Allocate tokens for beginning and end
        begin_tokens = int(target_tokens * 0.6)  # 60% for beginning
        end_tokens = target_tokens - begin_tokens  # Rest for end
        
        # Encode the full text to tokens
        all_tokens = self.tokenizer.encode(text)
        
        # Take tokens from beginning and end
        beginning = self.tokenizer.decode(all_tokens[:begin_tokens])
        ending = self.tokenizer.decode(all_tokens[-end_tokens:])
        
        # Add a note about truncation
        truncation_note = "\n\n[...content truncated for brevity...]\n\n"
        
        return beginning + truncation_note + ending
    
    def hard_truncate(self, text: str) -> str:
        """Perform a more aggressive truncation when smart truncation is insufficient."""
        token_count = self.count_tokens(text)
        if token_count <= self.config.max_tokens:
            return text
            
        # Simply truncate to token limit
        target_tokens = int(self.config.max_tokens * 0.95)  # 95% of max
        tokens = self.tokenizer.encode(text)[:target_tokens]
        truncated = self.tokenizer.decode(tokens)
        
        # Add truncation indicator
        return truncated + "\n\n[content truncated]"
    
    def force_truncate_to_token_limit(self, text: str) -> str:
        """Force truncate to exactly the token limit as a last resort."""
        tokens = self.tokenizer.encode(text)[:self.config.max_tokens]
        return self.tokenizer.decode(tokens)
    
    def summarize_content(self, text: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Summarize content to reduce token count.
        
        This is a placeholder for an actual implementation which might:
        1. Call an LLM API to generate a summary
        2. Use extractive summarization techniques
        3. Apply domain-specific summarization logic
        
        Args:
            text: Text to summarize
            context: Additional context to guide summarization
            
        Returns:
            Summarized text
        """
        # Placeholder implementation - in a real scenario, you would call 
        # an external summarization service or implement summarization logic
        
        # For now, we'll use a simple extractive approach
        paragraphs = re.split(r'\n\s*\n', text)
        
        if len(paragraphs) <= 3:
            return text
            
        # Take first paragraph (intro), last paragraph (conclusion), 
        # and one from the middle
        summary_paragraphs = [
            paragraphs[0],
            paragraphs[len(paragraphs) // 2],
            paragraphs[-1]
        ]
        
        summary = "\n\n".join(summary_paragraphs)
        summary = f"{summary}\n\n[This content has been summarized to fit within token limits]"
        
        return summary
    
    def chunk_prompt(self, text: str, max_chunk_tokens: int = 4000) -> List[str]:
        """
        Split a prompt into multiple chunks that can be processed sequentially.
        
        This is useful for processing very long documents that need to be analyzed
        in parts and then combined.
        
        Args:
            text: Text to split into chunks
            max_chunk_tokens: Maximum tokens per chunk
            
        Returns:
            List of text chunks
        """
        chunks = []
        tokens = self.tokenizer.encode(text)
        
        # Split tokens into chunks of max_chunk_tokens
        for i in range(0, len(tokens), max_chunk_tokens):
            chunk_tokens = tokens[i:i + max_chunk_tokens]
            chunk_text = self.tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)
            
        return chunks
    
    def optimize_json_prompt(self, json_data: Dict[str, Any], 
                           priorities: Dict[str, int] = None) -> Dict[str, Any]:
        """
        Optimize a JSON-structured prompt by selectively trimming fields
        based on priority.
        
        Args:
            json_data: The JSON data to optimize
            priorities: Dictionary mapping fields to priority values (higher = more important)
            
        Returns:
            Optimized JSON data
        """
        # Convert to string to check token count
        json_str = json.dumps(json_data)
        if self.is_within_limits(json_str):
            return json_data
            
        # Default priorities if none provided
        if not priorities:
            priorities = {key: 1 for key in json_data.keys()}
            
        # Sort fields by priority (descending)
        sorted_fields = sorted(json_data.keys(), 
                              key=lambda k: priorities.get(k, 0), 
                              reverse=True)
        
        # Rebuild JSON, optimizing each field in priority order
        optimized_json = {}
        running_json = {}
        
        for field in sorted_fields:
            # Check if adding this field would exceed limits
            field_value = json_data[field]
            
            # For string fields, we can optimize the content
            if isinstance(field_value, str):
                # Calculate remaining token budget
                current_json_str = json.dumps(running_json)
                current_tokens = self.count_tokens(current_json_str)
                remaining_tokens = self.config.max_tokens - current_tokens - 100  # Buffer
                
                if remaining_tokens <= 0:
                    continue  # Skip this field entirely
                
                # Optimize the string field to fit remaining budget
                if self.count_tokens(field_value) > remaining_tokens:
                    # Truncate the field value to fit
                    tokens = self.tokenizer.encode(field_value)[:remaining_tokens]
                    field_value = self.tokenizer.decode(tokens)
                    field_value += " [truncated]"
            
            # For non-string fields like lists, we might need custom handling
            # (simplified for this example)
            
            # Add the field to our running JSON
            optimized_json[field] = field_value
            running_json[field] = field_value
            
            # Check if we've exceeded the limit
            if not self.is_within_limits(json.dumps(running_json)):
                # Remove the last added field and break
                del optimized_json[field]
                break
                
        return optimized_json

    def extract_article_knowledge(self, article_text: str, 
                                focus_areas: List[str] = None,
                                max_tokens: int = 400) -> str:
        """
        Extract key knowledge, facts and relevant information from news articles.
        
        This method focuses on:
        1. Identifying sentences containing factual information
        2. Extracting content related to focus areas
        3. Removing redundant or less informative content
        
        Args:
            article_text: The full text of the article
            focus_areas: List of topics/areas to prioritize
            max_tokens: Maximum tokens to keep
            
        Returns:
            Extracted knowledge and facts from the article
        """
        # Split into sentences (simple approach)
        sentences = re.split(r'(?<=[.!?])\s+', article_text)
        
        # Score each sentence for relevance and information content
        scored_sentences = []
        
        for sentence in sentences:
            # Skip very short sentences
            if len(sentence.split()) < 5:
                continue
                
            # Base information score - favor sentences with facts, numbers, names
            info_score = 0
            
            # Facts often contain numbers
            if re.search(r'\d+', sentence):
                info_score += 2
                
            # Named entities often start with capital letters (simplified approach)
            capitalized_words = re.findall(r'\b[A-Z][a-z]+\b', sentence)
            info_score += min(len(capitalized_words), 3)
            
            # Keywords related to facts
            fact_indicators = ['reported', 'announced', 'according to', 'study', 
                              'research', 'data', 'statistics', 'evidence',
                              'shows', 'demonstrates', 'confirms', 'reveals']
            for indicator in fact_indicators:
                if indicator.lower() in sentence.lower():
                    info_score += 1
            
            # Focus area relevance
            focus_score = 0
            if focus_areas:
                for area in focus_areas:
                    if area.lower() in sentence.lower():
                        focus_score += 3
            
            # Calculate combined score
            total_score = info_score * 0.7 + focus_score * 0.3
            scored_sentences.append((sentence, total_score))
        
        # Sort by score (descending)
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        
        # Take top sentences until we reach the token limit
        extracted_content = []
        token_count = 0
        
        for sentence, score in scored_sentences:
            sentence_tokens = self.count_tokens(sentence)
            if token_count + sentence_tokens <= max_tokens:
                extracted_content.append(sentence)
                token_count += sentence_tokens
            else:
                break
        
        # Re-order sentences to maintain the original flow
        # This preserves the article's narrative structure
        sentence_indices = {s: i for i, s in enumerate(sentences) if s in extracted_content}
        extracted_content.sort(key=lambda s: sentence_indices.get(s, 999))
        
        # Join the extracted sentences
        result = ' '.join(extracted_content)
        
        # Add a note if we've significantly reduced the content
        original_tokens = self.count_tokens(article_text)
        if token_count < original_tokens * 0.5:
            result += f"\n\n[Note: This is a condensed extract an article of {original_tokens} tokens]"
            
        return result 