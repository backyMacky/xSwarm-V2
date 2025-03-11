"""
Unified State Manager for xSwarm-V2

This module implements a centralized state management system, providing a unified
interface for managing application state, component states, and caching. It leverages
the Singleton pattern to ensure a single, globally accessible instance.

**Key Concepts:**

*   **State:** Represents data that can change over time, influencing the behavior of the system.
*   **Execution State:** Transient data related to the current execution flow.
*   **Global State:** Application-wide data accessible to all components.
*   **Component State:** Data specific to individual components.
*   **Caching:** Mechanism for storing and retrieving computed results to improve performance.
*   **Persistence:** Saving and loading state to/from durable storage.
*   **Event System:** Used for notifying components about state changes.

**Ontology:**

*   **StateManager:** The central class responsible for managing state and caching.
*   **CacheEntry:** Represents a single item in the cache, including metadata like expiration.
*   **Namespace:** A logical grouping for cache keys, preventing collisions.
*   **TTL (Time To Live):** Duration for which a cache entry remains valid.

**Business Logic:**

1.  **State Management:**
    *   Provides methods to set and retrieve values in execution state, global state, and component states.
    *   Emits events when state changes, allowing other parts of the system to react.

2.  **Caching:**
    *   Implements an in-memory cache with configurable size limit and default TTL.
    *   Uses a standardized key generation mechanism with optional namespaces.
    *   Automatically evicts entries based on expiration and least recently used (LRU) policy.
    *   Provides methods for setting, getting, invalidating, and clearing cache entries.
    *   Tracks cache statistics (hits, misses, evictions).

3.  **Persistence:**
    *   Periodically persists state to disk (JSON format) in a background thread.
    *   Loads persisted state on initialization.
    *   Handles potential errors during persistence operations.

4.  **Specialized Caching:**
    *   Provides utility functions for caching common operations like DOM parsing and template rendering.

5.  **Decorator:**
    *   Offers a `cached_result` decorator to easily cache the results of functions.
"""

import os
import json
import time
import pickle
import logging
import hashlib
import threading
from functools import wraps
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable, Tuple, Union, Set

from services.utils.event_system import EventSystem, EventType, Event

class CacheEntry:
    """
    Represents a cached item with associated metadata.

    Attributes:
        key (str): The unique key identifying the cached item.
        value (Any): The actual cached data.
        created_at (datetime): Timestamp indicating when the entry was created.
        expires_at (datetime): Timestamp indicating when the entry will expire.
        hits (int): Number of times the entry has been accessed.
    """

    def __init__(self, key: str, value: Any, ttl: int = 3600):
        """
        Initializes a new CacheEntry.

        Args:
            key (str): Cache key.
            value (Any): The value to be cached.
            ttl (int): Time-to-live in seconds (default: 3600 - 1 hour).
        """
        self.key = key
        self.value = value
        self.created_at = datetime.now()
        self.expires_at = self.created_at + timedelta(seconds=ttl)
        self.hits = 0

    def is_expired(self) -> bool:
        """
        Checks if the cache entry has expired.

        Returns:
            bool: True if expired, False otherwise.
        """
        return datetime.now() > self.expires_at

    def hit(self):
        """
        Records a cache hit (access).
        """
        self.hits += 1

    def extend(self, seconds: int = 3600):
        """
        Extends the expiration time of the cache entry.

        Args:
            seconds (int): Number of seconds to extend the TTL (default: 3600).
        """
        self.expires_at = datetime.now() + timedelta(seconds=seconds)


class StateManager:
    """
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
    """
    _instance = None
    _lock = threading.RLock()

    def __new__(cls):
        """
        Singleton pattern implementation.
        """
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(StateManager, cls).__new__(cls)
                cls._instance._initialize()
            return cls._instance

    def _initialize(self):
        """
        Initializes the StateManager instance.  Sets up the event system, logger,
        state dictionaries, cache, and persistence settings.
        """
        self.event_system = EventSystem()
        self.logger = logging.getLogger(__name__)

        # Runtime state
        self.execution_state = {}  # type: Dict[str, Any]
        self.global_state = {}  # type: Dict[str, Any]
        self.component_states = {}  # type: Dict[str, Dict[str, Any]]

        # Caching
        self.memory_cache = {}  # type: Dict[str, CacheEntry]
        self.cache_stats = {"hits": 0, "misses": 0, "evictions": 0}  # type: Dict[str, int]
        self.cache_size_limit = 1000
        self.default_ttl = 3600  # 1 hour

        # Persistence settings
        self.persistence_enabled = True
        self.persistence_interval = 300  # 5 minutes
        self.persistence_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "storage", "state"
        )

        # Create storage directory if it doesn't exist
        if not os.path.exists(self.persistence_dir):
            os.makedirs(self.persistence_dir)

        # Initialize from persisted state if available
        self._load_persisted_state()

        # Start persistence thread
        if self.persistence_enabled:
            self._start_persistence_thread()

    def _generate_key(self, key: str, namespace: str = None) -> str:
        """
        Generates a standardized cache key, optionally with a namespace.

        Args:
            key (str): The base key.
            namespace (str, optional): The namespace for the key.  Defaults to None.

        Returns:
            str: The standardized cache key.
        """
        if namespace:
            return f"{namespace}:{key}"
        return key

    def _compute_hash(self, value: Any) -> str:
        """
        Computes a hash for any object to be used as part of a cache key.  Handles
        various data types, including lists, dictionaries, and sets.  Provides
        special handling for unpicklable objects like bound methods and thread locks.

        Args:
            value (Any): The value to hash.

        Returns:
            str: The MD5 hash of the value, or a fallback identifier if hashing fails.
        """
        try:
            if isinstance(value, (str, int, float, bool)):
                return hashlib.md5(str(value).encode()).hexdigest()
            elif isinstance(value, (list, tuple)):
                # Handle lists and tuples by hashing their items individually
                hash_parts = []
                for item in value:
                    try:
                        hash_parts.append(self._compute_hash(item))
                    except:
                        hash_parts.append("unhashable-item")
                return hashlib.md5(str(hash_parts).encode()).hexdigest()
            elif isinstance(value, dict):
                # Handle dictionaries by hashing keys and values separately
                hash_parts = []
                for k, v in sorted(value.items()):  # Sort to ensure consistent hash
                    try:
                        k_hash = self._compute_hash(k)
                        v_hash = self._compute_hash(v)
                        hash_parts.append(f"{k_hash}:{v_hash}")
                    except:
                        hash_parts.append(f"{str(k)}:unhashable-value")
                return hashlib.md5(str(hash_parts).encode()).hexdigest()
            elif isinstance(value, set):
                # Handle sets by converting to sorted list first
                return self._compute_hash(sorted(list(value)))
            else:
                # For custom objects, use their string representation
                # Check for common unpicklable types
                if hasattr(value, "__self__") and hasattr(value, "__func__"):
                    # Handle bound methods
                    return hashlib.md5(f"{id(value.__self__)}:{value.__func__.__name__}".encode()).hexdigest()
                elif str(type(value)).find("thread") != -1 or str(type(value)).find("RLock") != -1:
                    # Handle thread objects and locks
                    return hashlib.md5(f"thread-object:{id(value)}".encode()).hexdigest()
                else:
                    return hashlib.md5(str(value).encode()).hexdigest()
        except Exception as e:
            self.logger.warning(f"Error computing hash: {str(e)}")
            # Fallback to timestamp-based unique identifier
            return f"unhashable-{time.time()}"

    # ============================
    # State Management
    # ============================

    def set_execution_state(self, key: str, value: Any):
        """
        Sets a value in the execution state.

        Args:
            key (str): The key for the state value.
            value (Any): The value to store.
        """
        with self._lock:
            self.execution_state[key] = value

        # Emit state change event
        self.event_system.emit(
            EventType.STATE_CHANGE,
            f"Execution state updated: {key}",
            source="StateManager",
            data={"key": key, "type": "execution_state"}
        )

    def get_execution_state(self, key: str, default: Any = None) -> Any:
        """
        Retrieves a value from the execution state.

        Args:
            key (str): The key for the state value.
            default (Any, optional): The default value to return if the key is not found. Defaults to None.

        Returns:
            Any: The value associated with the key, or the default value if the key is not found.
        """
        with self._lock:
            return self.execution_state.get(key, default)

    def set_global_state(self, key: str, value: Any):
        """
        Sets a value in the global state.

        Args:
            key (str): The key for the state value.
            value (Any): The value to store.
        """
        with self._lock:
            self.global_state[key] = value

        # Emit state change event
        self.event_system.emit(
            EventType.STATE_CHANGE,
            f"Global state updated: {key}",
            source="StateManager",
            data={"key": key, "type": "global_state"}
        )

    def get_global_state(self, key: str, default: Any = None) -> Any:
        """
        Retrieves a value from the global state.

        Args:
            key (str): The key for the state value.
            default (Any, optional): The default value to return if the key is not found. Defaults to None.

        Returns:
            Any: The value associated with the key, or the default value if the key is not found.
        """
        with self._lock:
            return self.global_state.get(key, default)

    def set_component_state(self, component: str, key: str, value: Any):
        """
        Sets a value in the state of a specific component.

        Args:
            component (str): The name of the component.
            key (str): The key for the state value within the component.
            value (Any): The value to store.
        """
        with self._lock:
            if component not in self.component_states:
                self.component_states[component] = {}
            self.component_states[component][key] = value

        # Emit state change event
        self.event_system.emit(
            EventType.STATE_CHANGE,
            f"Component state updated: {component}.{key}",
            source="StateManager",
            data={"component": component, "key": key, "type": "component_state"}
        )

    def get_component_state(self, component: str, key: str, default: Any = None) -> Any:
        """
        Retrieves a value from the state of a specific component.

        Args:
            component (str): The name of the component.
            key (str): The key for the state value within the component.
            default (Any, optional): The default value to return if the key is not found. Defaults to None.

        Returns:
            Any: The value associated with the key, or the default value if the key is not found.
        """
        with self._lock:
            if component not in self.component_states:
                return default
            return self.component_states[component].get(key, default)

    def get_component_states(self, component: str) -> Dict:
        """
        Retrieves all state values for a given component.

        Args:
            component (str): The name of the component.

        Returns:
            Dict: A dictionary containing all state values for the component.  Returns an empty dictionary if the component is not found.
        """
        with self._lock:
            return self.component_states.get(component, {}).copy()

    # ============================
    # Caching
    # ============================

    def cache_set(self, key: str, value: Any, ttl: int = None, namespace: str = None):
        """
        Sets a value in the cache.

        Args:
            key (str): The cache key.
            value (Any): The value to cache.
            ttl (int, optional): The time-to-live in seconds.  If None, uses the default TTL. Defaults to None.
            namespace (str, optional): The namespace for the key. Defaults to None.
        """
        with self._lock:
            # Generate standardized key
            cache_key = self._generate_key(key, namespace)

            # Set TTL
            ttl = ttl if ttl is not None else self.default_ttl

            # Create cache entry
            entry = CacheEntry(cache_key, value, ttl)

            # Check if we need to evict entries
            if len(self.memory_cache) >= self.cache_size_limit:
                self._evict_cache_entries()

            # Store in cache
            self.memory_cache[cache_key] = entry

    def cache_get(self, key: str, namespace: str = None, default: Any = None) -> Any:
        """
        Retrieves a value from the cache.

        Args:
            key (str): The cache key.
            namespace (str, optional): The namespace for the key. Defaults to None.
            default (Any, optional): The default value to return if the key is not found or expired. Defaults to None.

        Returns:
            Any: The cached value, or the default value if not found or expired.
        """
        with self._lock:
            # Generate standardized key
            cache_key = self._generate_key(key, namespace)

            # Check if key exists
            if cache_key not in self.memory_cache:
                self.cache_stats["misses"] += 1
                self.event_system.emit(
                    EventType.CACHE_MISS,
                    f"Cache miss: {cache_key}",
                    source="StateManager"
                )
                return default

            # Get entry
            entry = self.memory_cache[cache_key]

            # Check if expired
            if entry.is_expired():
                del self.memory_cache[cache_key]
                self.cache_stats["misses"] += 1
                self.event_system.emit(
                    EventType.CACHE_MISS,
                    f"Cache miss (expired): {cache_key}",
                    source="StateManager"
                )
                return default

            # Record hit and return value
            entry.hit()
            self.cache_stats["hits"] += 1
            self.event_system.emit(
                EventType.CACHE_HIT,
                f"Cache hit: {cache_key}",
                source="StateManager"
            )
            return entry.value

    def cache_invalidate(self, key: str, namespace: str = None) -> bool:
        """
        Invalidates (removes) a specific cache entry.

        Args:
            key (str): The cache key.
            namespace (str, optional): The namespace for the key. Defaults to None.

        Returns:
            bool: True if the entry was found and invalidated, False otherwise.
        """
        with self._lock:
            # Generate standardized key
            cache_key = self._generate_key(key, namespace)

            # Delete if exists
            if cache_key in self.memory_cache:
                del self.memory_cache[cache_key]
                return True
            return False

    def cache_clear(self, namespace: str = None):
        """
        Clears the cache.  If a namespace is provided, only clears entries within that namespace.

        Args:
            namespace (str, optional): The namespace to clear. If None, clears the entire cache. Defaults to None.
        """
        with self._lock:
            if namespace:
                # Clear only namespace entries
                prefix = f"{namespace}:"
                keys_to_delete = [k for k in self.memory_cache if k.startswith(prefix)]
                for key in keys_to_delete:
                    del self.memory_cache[key]
            else:
                # Clear all entries
                self.memory_cache.clear()

    def _evict_cache_entries(self):
        """
        Evicts cache entries to maintain the cache size limit.  First removes expired entries,
        then removes the least recently used (LRU) entries if necessary.
        """
        with self._lock:
            # First pass: remove expired entries
            expired_keys = [k for k, v in self.memory_cache.items() if v.is_expired()]
            for key in expired_keys:
                del self.memory_cache[key]
                self.cache_stats["evictions"] += 1

            # If still over limit, remove least used entries
            if len(self.memory_cache) >= self.cache_size_limit:
                # Sort by hits (ascending) and then by creation time (oldest first)
                sorted_entries = sorted(
                    self.memory_cache.items(),
                    key=lambda x: (x[1].hits, x[1].created_at)
                )

                # Remove oldest 10% of entries (or at least one)
                num_to_remove = max(1, int(self.cache_size_limit * 0.1))
                for i in range(min(num_to_remove, len(sorted_entries))):
                    del self.memory_cache[sorted_entries[i][0]]
                    self.cache_stats["evictions"] += 1

    # ============================
    # Persistence
    # ============================

    def _persistence_worker(self):
        """
        Background worker thread that periodically persists the state to disk.
        """
        while self.persistence_enabled:
            try:
                self._persist_state()
            except Exception as e:
                self.logger.error(f"Error persisting state: {str(e)}")

            # Sleep for the configured interval
            time.sleep(self.persistence_interval)

    def _start_persistence_thread(self):
        """
        Starts the background persistence thread.
        """
        thread = threading.Thread(target=self._persistence_worker, daemon=True)
        thread.start()

    def _persist_state(self):
        """
        Persists the current state (global and component states) to a JSON file.
        """
        with self._lock:
            # Prepare state to persist
            persistent_state = {
                "global_state": self.global_state,
                "component_states": self.component_states,
                "timestamp": datetime.now().isoformat()  # Include a timestamp
            }

            # Write to file
            state_file = os.path.join(self.persistence_dir, "app_state.json")
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(persistent_state, f, indent=2, default=str) # Use default=str for serialization

    def _load_persisted_state(self):
        """
        Loads the persisted state from the JSON file.
        """
        state_file = os.path.join(self.persistence_dir, "app_state.json")
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    persisted = json.load(f)

                    # Restore states
                    self.global_state = persisted.get("global_state", {})
                    self.component_states = persisted.get("component_states", {})

                    self.logger.info(f"Loaded persisted state from {state_file}")
            except Exception as e:
                self.logger.error(f"Error loading persisted state: {str(e)}")

    # ============================
    # Stats and Diagnostics
    # ============================

    def get_cache_stats(self) -> Dict:
        """
        Retrieves cache statistics.

        Returns:
            Dict: A dictionary containing cache statistics (hits, misses, evictions, size, hit_ratio).
        """
        with self._lock:
            stats = self.cache_stats.copy()
            stats["size"] = len(self.memory_cache)
            stats["hit_ratio"] = (
                stats["hits"] / (stats["hits"] + stats["misses"])
                if stats["hits"] + stats["misses"] > 0
                else 0
            )
            return stats

    def get_state_summary(self) -> Dict:
        """
        Retrieves a summary of the current state.

        Returns:
            Dict: A dictionary containing a summary of the state, including counts of execution state entries,
                  global state entries, component state entries, a list of components, and cache statistics.
        """
        with self._lock:
            return {
                "execution_state_count": len(self.execution_state),
                "global_state_count": len(self.global_state),
                "component_state_count": sum(len(states) for states in self.component_states.values()),
                "components": list(self.component_states.keys()),
                "cache_stats": self.get_cache_stats()
            }

    # ============================
    # Specialized Caching Utilities
    # ============================

    def cache_dom_parse(self, html_content: str, parser: str = 'html.parser') -> Any:
        """
        Parses HTML content using BeautifulSoup and caches the resulting DOM object.

        Args:
            html_content (str): The HTML content to parse.
            parser (str, optional): The BeautifulSoup parser to use. Defaults to 'html.parser'.

        Returns:
            Any: The parsed BeautifulSoup object, or None if parsing fails.
        """
        import hashlib
        from bs4 import BeautifulSoup

        # Generate a hash of the content for caching
        content_hash = hashlib.md5(html_content.encode()).hexdigest()
        cache_key = f"dom_parse:{content_hash}:{parser}"

        # Try to get from cache
        cached = self.cache_get(cache_key)
        if cached is not None:
            return cached

        # Parse and cache
        try:
            soup = BeautifulSoup(html_content, parser)
            self.cache_set(cache_key, soup, ttl=3600)  # Cache for 1 hour
            return soup
        except Exception as e:
            self.logger.error(f"Error parsing HTML: {str(e)}")
            return None

    def cache_template_render(self, template_name: str, context: Dict[str, Any], ttl: int = 300) -> str:
        """
        Renders a template with the given context and caches the result.  Supports Jinja2, Markdown, and string templates.

        Args:
            template_name (str): The name of the template file.
            context (Dict[str, Any]): The context dictionary to pass to the template engine.
            ttl (int, optional): The time-to-live for the cached rendered template (seconds). Defaults to 300.

        Returns:
            str: The rendered template, or an empty string if rendering fails.
        """
        # Generate a hash of the context
        context_hash = self._compute_hash(context)
        cache_key = f"template:{template_name}:{context_hash}"

        # Try to get from cache
        cached = self.cache_get(cache_key)
        if cached is not None:
            return cached

        # Import here to avoid circular imports
        try:
            # This handles various template engines that might be used
            rendered = self._render_template(template_name, context)
            if rendered:
                self.cache_set(cache_key, rendered, ttl=ttl)
            return rendered
        except Exception as e:
            self.logger.error(f"Error rendering template {template_name}: {str(e)}")
            return ""

    def _render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Renders a template using the appropriate engine based on the file extension.

        Args:
            template_name (str): The name of the template file.
            context (Dict[str, Any]): The context dictionary.

        Returns:
            str: The rendered template.
        """
        # Detect what template engine to use based on the file extension
        if template_name.endswith('.jinja2') or template_name.endswith('.j2'):
            return self._render_jinja2_template(template_name, context)
        elif template_name.endswith('.md'):
            return self._render_markdown_template(template_name, context)
        else:
            return self._render_string_template(template_name, context)

    def _render_jinja2_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Renders a Jinja2 template."""
        try:
            from jinja2 import Template

            # Load template file
            template_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "templates", template_name
            )

            if not os.path.exists(template_path):
                self.logger.error(f"Template not found: {template_path}")
                return ""

            with open(template_path, 'r', encoding='utf-8') as f:
                template_string = f.read()

            template = Template(template_string)
            return template.render(**context)
        except ImportError:
            self.logger.error("Jinja2 not installed")
            return ""
        except Exception as e:
            self.logger.error(f"Error rendering Jinja2 template: {str(e)}")
            return ""

    def _render_markdown_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Renders a Markdown template, first substituting variables and then converting to HTML."""
        try:
            import markdown
            from string import Template

            # Load template file
            template_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                "templates", template_name
            )

            if not os.path.exists(template_path):
                self.logger.error(f"Template not found: {template_path}")
                return ""

            with open(template_path, 'r', encoding='utf-8') as f:
                template_string = f.read()

            # First substitute variables
            template = Template(template_string)
            filled_md = template.safe_substitute(context)

            # Then convert to HTML
            html = markdown.markdown(
                filled_md,
                extensions=['extra', 'codehilite', 'tables', 'toc']
            )
            return html
        except ImportError:
            self.logger.error("Markdown library not installed")
            return ""
        except Exception as e:
            self.logger.error(f"Error rendering markdown template: {str(e)}")
            return ""

    def _render_string_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Renders a simple string template using Python's string.Template.  This is a fallback
        for when no specific template engine is detected.
        """
        try:
            from string import Template

            # Check if template_name is already a string template
            if not os.path.exists(template_name) and "${" in template_name:
                template_string = template_name
            else:
                # Try to load as a file
                template_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "templates", template_name
                )

                if not os.path.exists(template_path):
                    self.logger.warning(f"Template not found, using raw string: {template_name}")
                    template_string = template_name
                else:
                    with open(template_path, 'r', encoding='utf-8') as f:
                        template_string = f.read()

            template = Template(template_string)
            return template.safe_substitute(context)
        except Exception as e:
            self.logger.error(f"Error rendering string template: {str(e)}")
            return template_name # Return original in case of error

    # ============================
    # DOM Caching and Processing
    # ============================

    def cached_dom_operation(self, html_content: str, operation: Callable, parser: str = 'html.parser'):
        """
        Performs a cached operation on a DOM parsed from HTML content.

        Args:
            html_content (str): The HTML content.
            operation (Callable): A function that takes a BeautifulSoup object and returns a result.
            parser (str, optional): The BeautifulSoup parser to use. Defaults to 'html.parser'.

        Returns:
            Any: The result of the operation, or None if parsing or the operation fails.
        """
        # Parse the DOM (cached)
        soup = self.cache_dom_parse(html_content, parser)
        if not soup:
            return None

        # Generate a cache key for the operation
        operation_name = operation.__name__ if hasattr(operation, '__name__') else 'custom_operation'
        content_hash = self._compute_hash(html_content)
        cache_key = f"dom_operation:{operation_name}:{content_hash}"

        # Try to get from cache
        cached = self.cache_get(cache_key)
        if cached is not None:
            return cached

        # Perform operation and cache
        try:
            result = operation(soup)
            self.cache_set(cache_key, result, ttl=3600)  # Cache for 1 hour
            return result
        except Exception as e:
            self.logger.error(f"Error in DOM operation {operation_name}: {str(e)}")
            return None

    def extract_text_from_html(self, html_content: str) -> str:
        """
        Extracts all text from HTML content (cached).

        Args:
            html_content (str): The HTML content.

        Returns:
            str: The extracted text.
        """
        def extract_text(soup):
            return soup.get_text(separator=' ', strip=True)

        return self.cached_dom_operation(html_content, extract_text) or ""

    def extract_links_from_html(self, html_content: str) -> List[Dict[str, str]]:
        """
        Extracts all links (href and text) from HTML content (cached).

        Args:
            html_content (str): The HTML content.

        Returns:
            List[Dict[str, str]]: A list of dictionaries, where each dictionary represents a link
                                  and contains 'text' and 'href' keys.
        """
        def extract_links(soup):
            links = []
            for a in soup.find_all('a', href=True):
                links.append({
                    'text': a.get_text(strip=True),
                    'href': a['href']
                })
            return links

        return self.cached_dom_operation(html_content, extract_links) or []


# Create a decorator for caching function results
def cached_result(namespace: str = None, ttl: int = None):
    """
    Decorator for caching function results
    
    Args:
        namespace (str, optional): Cache namespace
        ttl (int, optional): Cache TTL in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Get state manager
            state_manager = StateManager()
            
            # Generate a cache key based on function name and arguments
            func_name = func.__name__
            args_hash = state_manager._compute_hash((args, kwargs))
            cache_key = f"{func_name}:{args_hash}"
            
            # Try to get from cache
            cached = state_manager.cache_get(cache_key, namespace=namespace)
            if cached is not None:
                return cached
            
            # Call function and cache result
            result = func(*args, **kwargs)
            
            # Check if result is picklable before caching
            # This prevents issues with unpicklable objects like thread locks
            try:
                # Try to pickle the result to see if it's picklable
                pickle.dumps(result)
                # If it's picklable, cache it
                state_manager.cache_set(cache_key, result, ttl=ttl, namespace=namespace)
            except Exception as e:
                # If it's not picklable, log a warning but don't attempt to cache
                state_manager.logger.warning(f"Result for {func_name} is not picklable and won't be cached: {str(e)}")
                
            return result
        return wrapper
    return decorator 