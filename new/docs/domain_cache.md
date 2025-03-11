# DomainCache Documentation

## Overview

The `DomainCache` class provides an enhanced domain-aware caching system with Time-to-Live (TTL) and domain filtering capabilities. It is designed to store and retrieve cached content from web scraping activities while enforcing domain-specific rules, such as trusted, blocked, and unknown domains. In addition, it implements rate limiting for unknown domains to avoid abuse.

## Features

- **Domain Categorization:** Quickly categorizes domains as trusted, blocked, or unknown based on predefined lists.
- **Caching with TTL:** Each cached content is associated with a timestamp. The cache checks that content is still valid against a default TTL (48 hours by default).
- **Access Control:** Provides methods to determine if a URL is allowed to be cached based on its domain characteristics and rate limiting rules.
- **Metrics and Reporting:** Offers comprehensive metrics on cache usage, including counts of cached URLs, total cache size, and per-domain statistics.
- **Cleanup:** Supports cleaning up expired cache entries to maintain an optimal cache state.

## Dependencies

- **Python Standard Libraries:** `os`, `json`, `datetime`, `hashlib`, `logging`.
- **URL Parsing:** Uses `urlparse` (from the `urllib.parse` module) to extract domains from URLs.
- **Configuration Object:** Requires a configuration object (`config`) that includes:
  - `SCRAPER_TRUSTED_DOMAINS`: A list of domains considered safe.
  - `SCRAPER_BLOCKED_DOMAINS`: A list of domains that should be blocked.
  - `SCRAPER_RATE_LIMIT_DELAY`: A delay (in seconds) to enforce rate limiting for unknown domains.

## File Structure

- The cache is stored in a directory (default: `cache`).
- Cached entries are saved as JSON files named using an MD5 hash of the URL (e.g., `<url_hash>.json`).
- Two key JSON files are used:
  - `domain_index.json`: Maintains an index of cached URLs along with metadata such as first seen and last accessed times.
  - `domain_stats.json`: Stores statistics for domains based on their categorization (trusted, blocked, unknown).

## Class Details: `DomainCache`

The `DomainCache` class manages caching with an emphasis on domain filtering and accurate TTL enforcement. It includes methods for storing and retrieving cache entries, as well as updating and gathering statistics on cache usage.

### Initialization

#### `__init__(self, config: Config)`

- **Purpose:** Initializes the caching system, sets up the cache directory, and loads or initializes the index and domain statistics.
- **Behavior:**
  - Creates the cache directory if it does not exist.
  - Loads the `domain_index.json` file or initializes it to track URLs and domains.
  - Loads the `domain_stats.json` file or initializes it using the lists of trusted and blocked domains provided in the configuration.
  - Sets a default TTL of 48 hours for cache entries.
- **Parameters:**
  - `config`: A configuration object containing settings and domain lists.

### Helper Methods

#### `_load_json(self, filepath: str, default: dict) -> dict`

- **Purpose:** Loads a JSON file. If the file does not exist or an error occurs while loading, it returns a default dictionary.
- **Parameters:**
  - `filepath`: Path to the JSON file.
  - `default`: Default value to return if loading fails.

#### `_save_json(self, filepath: str, data: dict)`

- **Purpose:** Saves a given dictionary to a JSON file at the specified path. Logs an error if the operation fails.
- **Parameters:**
  - `filepath`: Target file path for saving data.
  - `data`: The data dictionary to be saved in JSON format.

### Domain Categorization

#### `get_domain_category(self, domain: str) -> str`

- **Purpose:** Categorizes a domain as `trusted`, `blocked`, or `unknown`.
- **Behavior:**
  - Returns `trusted` if the domain is in `config.SCRAPER_TRUSTED_DOMAINS`.
  - Returns `blocked` if the domain is in `config.SCRAPER_BLOCKED_DOMAINS`.
  - Returns `unknown` otherwise.
- **Parameters:**
  - `domain`: The domain extracted from a URL.

### Domain Access Control

#### `is_allowed(self, url: str) -> tuple[bool, str]`

- **Purpose:** Determines if a URL is permitted to be cached. It enforces domain rules and rate limiting for unknown domains.
- **Behavior:**
  - If the domain is blocked, increments the block counter and denies caching.
  - For unknown domains, checks the last access time and enforces rate limiting based on `SCRAPER_RATE_LIMIT_DELAY`.
- **Returns:** A tuple `(allowed, reason)` indicating whether caching is allowed and providing a reason if it is not.

### Caching Operations

#### `get(self, url: str) -> Optional[Dict]`

- **Purpose:** Retrieves cached content for a given URL if it is still valid within its TTL.
- **Process:**
  - Checks if the URL is allowed using `is_allowed`.
  - Constructs the cache file path using an MD5 hash of the URL.
  - Validates the cached timestamp against the default TTL.
  - Updates the hit count statistics and returns the cached content if valid; otherwise, returns `None`.
- **Returns:** The cached content as a dictionary if valid, or `None` if access is denied or the content has expired.

#### `set(self, url: str, content: Any)`

- **Purpose:** Stores content in the cache associated with a URL.
- **Process:**
  - Verifies if caching is allowed for the URL.
  - Saves the content along with the current timestamp to a JSON file named after the MD5 hash of the URL.
  - Updates the domain index with first seen and last accessed timestamps.
  - Updates domain statistics, particularly for unknown domains.
- **Parameters:**
  - `url`: The URL associated with the content.
  - `content`: The data/content to be cached.

### Metrics and Reporting

#### `get_domain_metrics(self) -> Dict`

- **Purpose:** Returns comprehensive metrics about the cached data and domain usage.
- **Metrics Included:**
  - The count of domains in each category (trusted, blocked, unknown).
  - Cache statistics such as the total number of cached URLs and their combined file size in bytes.
  - Per-domain hit and block statistics.

### Cleanup

#### `cleanup(self, max_age: timedelta = None)`

- **Purpose:** Removes expired cache entries that have exceeded the TTL or a specified maximum age.
- **Process:**
  - Iterates over each cached entry in the index.
  - If an entry's age exceeds the TTL (or provided `max_age`), the corresponding cache file is deleted.
  - The cache index is updated to remove references to expired URLs.
- **Parameters:**
  - `max_age` (optional): A custom time duration to replace the default TTL for cleanup purposes.

## Error Handling and Logging

- The class uses Python's `logging` module to record errors and other significant events, such as cache access denials or cleanup operations.
- If file I/O operations or JSON parsing fail, the class logs the error and uses default values to maintain functionality.

## Usage Example

```python
from services.domain_cache import DomainCache
from config_module import Config  # Your configuration module

# Create a configuration object with necessary domain settings
config = Config(
    SCRAPER_TRUSTED_DOMAINS=['example.com', 'trusted.com'],
    SCRAPER_BLOCKED_DOMAINS=['blocked.com'],
    SCRAPER_RATE_LIMIT_DELAY=60  # in seconds
    # ... other settings ...
)

# Initialize the DomainCache
cache = DomainCache(config)

# Set cache for a specific URL
url = "https://www.example.com/data"
content = {"data": "sample content"}
cache.set(url, content)

# Retrieve cached content
cached_content = cache.get(url)
if cached_content:
    print("Cached content:", cached_content)
else:
    print("No valid cache or cache expired.")

# Retrieve cache metrics
metrics = cache.get_domain_metrics()
print("Cache Metrics:", metrics)

# Clean up expired cache entries
cache.cleanup()
```

## Conclusion

The `DomainCache` class offers an efficient and robust solution to caching web-sourced content with a focus on maintaining quality and reliability. Its domain-based filtering, combined with TTL enforcement and comprehensive metrics, makes it a valuable tool in any web scraping or data retrieval project. 