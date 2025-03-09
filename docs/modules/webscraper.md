# webscraper

**Path:** `services/webscraper.py`

## Overview

This module provides functionality for scraping web content with intelligent filtering and processing.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: WebScraper

Enhanced web scraping class with smart caching, content analysis, and trusted source handling.

    This class provides functionalities to scrape web pages, extract relevant content, manage a cache,
    and handle domain-specific throttling to ensure polite and efficient web scraping.  It uses Google
    Custom Search for finding relevant URLs and parallel processing for faster scraping.  It supports
    different scraping methods (BeautifulSoup, Selenium, Playwright) through the `scrape_url` and
    `gather_articles` methods.  The default method is BeautifulSoup.

    Attributes:
        config (object): Configuration object containing settings like API keys, trusted domains, etc.
        domain_cache (DomainCache): An instance of DomainCache for managing domain-specific caching.
        cache (dict): A dictionary for in-memory caching of scraped content.
        domain_last_access (dict): Stores the last access time for each domain to implement rate limiting.
        logs_dir (str): Directory to store log files.
        cache_dir (str): Directory to store cached data.
        log_file (str): Path to the main log file.
        cache_file (str): Path to the file containing cache information.
        cache_index_file (str): Path to the cache index file.
        cache_index (dict): Loaded cache index data.
        logger (logging.Logger): Logger instance for logging events.
        results (dict): Stores scraping results like page count, errors, and keywords.
        max_workers (int): Maximum number of worker threads for parallel processing.
        lock (threading.RLock): Reentrant lock for thread-safe operations.
        _default_method (str):  The default scraping method to use ('beautifulsoup', 'selenium', 'playwright').
        _executor (ThreadPoolExecutor): Executor for parallel processing.
        progress_tracker (ProgressMonitor): Optional progress monitor for tracking async operations.



## Functions

### Function: `__init__(self, config)`

Initialize the WebScraper with the given configuration.

        Args:
            config: Configuration object containing API keys, settings, etc.

### Function: `set_default_method(self, method: str)`

Sets the default scraping method.

### Function: `_update_cache_index(self, url: str)`

Update the cache index with domain information.

        Args:
            url (str): The URL being added to the cache.

### Function: `_save_cache_index(self)`

Save the cache index to the `self.cache_index_file`.

### Function: `_update_keyword_scores(self, keywords: List[Tuple[str, float]])`

Update keyword scores in the `results` dictionary with thread safety.

        Args:
            keywords (List[Tuple[str, float]]): A list of (keyword, score) tuples.

### Function: `set_progress_tracker(self, progress_tracker)`

Sets a progress tracker for monitoring async operations.
        
        Args:
            progress_tracker (ProgressMonitor): An instance of ProgressMonitor

### Function: `_save_cache_info(self)`

Save detailed cache information to `self.cache_file`.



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

Generated at: 2025-03-09 20:14:20
