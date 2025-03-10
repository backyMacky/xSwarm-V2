# state_manager

**Path:** `services/utils/state_manager.py`

## Overview

This module provides functionality for managing application state.

## Table of Contents

- [Classes](#classes)
- [Functions](#functions)
- [Dependencies](#dependencies)
- [Usage Examples](#usage-examples)

## Classes

### Class: CacheEntry

Represents a cached item with associated metadata.

    Attributes:
        key (str): The unique key identifying the cached item.
        value (Any): The actual cached data.
        created_at (datetime): Timestamp indicating when the entry was created.
        expires_at (datetime): Timestamp indicating when the entry will expire.
        hits (int): Number of times the entry has been accessed.

### Class: StateManager

Centralized state manager and caching service for xSwarm-V2.

    Implements the Singleton pattern to ensure a single instance. Provides
    methods for managing execution state, global state, component states,
    and a general-purpose caching mechanism.

    Attributes:
        event_system (EventSystem):  Handles event subscriptions and emissions.
        logger (logging.Logger):  Used for logging.
        execution_state (Dict[str, Any]):  Stores transient execution-related data.
        global_state (Dict[str, Any]):  Stores application-wide state.
        component_states (Dict[str, Dict[str, Any]]): Stores state specific to individual components.
        memory_cache (Dict[str, CacheEntry]): In-memory cache.
        cache_stats (Dict[str, int]):  Cache performance statistics.
        cache_size_limit (int): Maximum number of entries in the cache.
        default_ttl (int): Default time-to-live for cache entries (seconds).
        persistence_enabled (bool):  Whether state persistence is enabled.
        persistence_interval (int):  Frequency of state persistence (seconds).
        persistence_dir (str): Directory for storing persisted state.



## Functions

### Function: `__init__(self, key: str, value: Any, ttl: int = 3600)`

Initializes a new CacheEntry.

        Args:
            key (str): Cache key.
            value (Any): The value to be cached.
            ttl (int): Time-to-live in seconds (default: 3600 - 1 hour).

### Function: `hit(self)`

Records a cache hit (access).

### Function: `extend(self, seconds: int = 3600)`

Extends the expiration time of the cache entry.

        Args:
            seconds (int): Number of seconds to extend the TTL (default: 3600).

### Function: `__new__(cls)`

Singleton pattern implementation.

### Function: `_initialize(self)`

Initializes the StateManager instance.  Sets up the event system, logger,
        state dictionaries, cache, and persistence settings.

### Function: `set_execution_state(self, key: str, value: Any)`

Sets a value in the execution state.

        Args:
            key (str): The key for the state value.
            value (Any): The value to store.

### Function: `set_global_state(self, key: str, value: Any)`

Sets a value in the global state.

        Args:
            key (str): The key for the state value.
            value (Any): The value to store.

### Function: `set_component_state(self, component: str, key: str, value: Any)`

Sets a value in the state of a specific component.

        Args:
            component (str): The name of the component.
            key (str): The key for the state value within the component.
            value (Any): The value to store.

### Function: `cache_set(self, key: str, value: Any, ttl: int = None, namespace: str = None)`

Sets a value in the cache.

        Args:
            key (str): The cache key.
            value (Any): The value to cache.
            ttl (int, optional): The time-to-live in seconds.  If None, uses the default TTL. Defaults to None.
            namespace (str, optional): The namespace for the key. Defaults to None.

### Function: `cache_clear(self, namespace: str = None)`

Clears the cache.  If a namespace is provided, only clears entries within that namespace.

        Args:
            namespace (str, optional): The namespace to clear. If None, clears the entire cache. Defaults to None.

### Function: `_evict_cache_entries(self)`

Evicts cache entries to maintain the cache size limit.  First removes expired entries,
        then removes the least recently used (LRU) entries if necessary.

### Function: `_persistence_worker(self)`

Background worker thread that periodically persists the state to disk.

### Function: `_start_persistence_thread(self)`

Starts the background persistence thread.

### Function: `_persist_state(self)`

Persists the current state (global and component states) to a JSON file.

### Function: `_load_persisted_state(self)`

Loads the persisted state from the JSON file.

### Function: `cached_dom_operation(self, html_content: str, operation: Callable, parser: str = 'html.parser')`

Performs a cached operation on a DOM parsed from HTML content.

        Args:
            html_content (str): The HTML content.
            operation (Callable): A function that takes a BeautifulSoup object and returns a result.
            parser (str, optional): The BeautifulSoup parser to use. Defaults to 'html.parser'.

        Returns:
            Any: The result of the operation, or None if parsing or the operation fails.

### Function: `extract_text(soup)`

The extract_text function provides specific functionality.

### Function: `extract_links(soup)`

The extract_links function provides specific functionality.

### Function: `cached_result(namespace: str = None, ttl: int = None)`

Decorator for caching function results
    
    Args:
        namespace (str, optional): Cache namespace
        ttl (int, optional): Cache TTL in seconds

### Function: `decorator(func)`

The decorator function provides specific functionality.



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

Generated at: 2025-03-10 23:11:17
