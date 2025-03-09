# prompt_manager

**Path:** `services/prompt_manager.py`

## Overview

This module provides functionality for managing and optimizing prompts for LLM interactions.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: PromptConfig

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

### Class: PromptManager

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

### Class: handles

The handles class provides functionality specific to this module.



## Functions

### Function: `__init__(self, config: Optional[PromptConfig] = None)`

Initialize the PromptManager with configuration settings.

### Function: `_setup_tokenizer(self)`

Set up the tokenizer based on the configured model.



## Dependencies

This module depends on the following:

- Core system modules
- External libraries

## Usage Examples

```python
# Example usage of this module
# (These examples can be manually added later)
```

---

Generated at: 2025-03-10 08:49:59
