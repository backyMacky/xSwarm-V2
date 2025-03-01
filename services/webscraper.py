from core import *  # Assuming this imports: os, datetime, logging, json, etc.
from services.domain_cache import DomainCache
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
import threading
from urllib.parse import urlparse
import hashlib
import time
from collections import defaultdict
from typing import List, Tuple, Dict, Optional
import requests
from bs4 import BeautifulSoup
import random

import logging
logger = logging.getLogger(__name__)


class WebScraper:
    """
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

    """

    METHOD_BEAUTIFULSOUP = "beautifulsoup"
    METHOD_SELENIUM = "selenium"  # Placeholder - not yet implemented
    METHOD_PLAYWRIGHT = "playwright"  # Placeholder - not yet implemented

    def __init__(self, config):
        """
        Initializes the WebScraper with configuration settings, sets up directories, logging, and cache.

        Args:
            config (object): Configuration object with scraper settings.  Should have attributes like:
                SCRAPER_MAX_WORKERS (int): Max concurrent workers. Defaults to 5.
                SCRAPER_USER_AGENTS (list): List of user agents to randomly choose from.
                SCRAPER_RATE_LIMIT_DELAY (float):  Delay in seconds between requests to the same domain.
                SCRAPER_MIN_CONTENT_LENGTH (int):  Minimum length of extracted content.
                SCRAPER_MAX_SPECIAL_CHAR_RATIO (float):  Maximum ratio of special characters to total characters.
                SCRAPER_MIN_AVG_WORD_LENGTH (float):  Minimum average word length.
                SCRAPER_MAX_AVG_WORD_LENGTH (float): Maximum average word length.
                SCRAPER_EXCERPT_LENGTH (int):  Maximum length of extracted excerpts.
                SCRAPER_BLOCKED_DOMAINS (list):  List of domains to block.
                SCRAPER_TRUSTED_DOMAINS (list): List of trusted domains.
                GOOGLE_API_KEY (str): Google Custom Search API key.
                GOOGLE_SEARCH_ENGINE_ID (str): Google Custom Search Engine ID.

        """
        self.config = config
        self.domain_cache = DomainCache(config)

        self.cache = {}  # In-memory cache,  OK. Kept from original code
        self.domain_last_access = {}  # Tracks last access time for each domain. OK. Kept from original code.

        # Create logs and cache directories, OK. Kept
        self.logs_dir = 'scraper_logs'
        self.cache_dir = 'scraper_cache'
        for directory in [self.logs_dir, self.cache_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory)

        # Initialize logging, OK. Kept.
        timestamp = datetime.now().strftime('%Y%m%d_%H%m%S')
        self.log_file = os.path.join(self.logs_dir, f'scraper_log_{timestamp}.txt')
        self.cache_file = os.path.join(self.logs_dir, f'cache_info_{timestamp}.json')

        # Cache index, OK. Kept
        self.cache_index_file = os.path.join(self.cache_dir, 'cache_index.json')
        self.cache_index = self._load_cache_index()

        # Set up logging, OK. Kept.
        self.logger = logging.getLogger(__name__)
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(file_handler)

        # Initialize results storage, OK. Kept.
        self.results = {
            'pages_scraped': 0,
            'errors': 0,
            'keywords': defaultdict(float),  # Use defaultdict for easier keyword scoring, OK.
            'url_data': {}
        }

        # Add parallel processing configuration, OK. Kept
        self.max_workers = getattr(config, 'SCRAPER_MAX_WORKERS', 5)  # Default to 5 workers

        # Add threading lock for thread safety, OK. Kept
        self.lock = threading.RLock()  # Use RLock for reentrancy

        # Default scraping method, NEW, but added correctly.
        self._default_method = self.METHOD_BEAUTIFULSOUP


    def set_default_method(self, method: str):
        """Sets the default scraping method."""
        if method in [self.METHOD_BEAUTIFULSOUP, self.METHOD_SELENIUM, self.METHOD_PLAYWRIGHT]:
            self._default_method = method
        else:
            raise ValueError(f"Invalid scraping method: {method}")

    def _load_cache_index(self) -> Dict:
        """
        Load or create the cache index.  Loads from `self.cache_index_file` if it exists,
        otherwise creates a new index.

        Returns:
            dict: The loaded or newly created cache index.
        """
        # OK. Kept function and docstrings.
        try:
            if os.path.exists(self.cache_index_file):
                with open(self.cache_index_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {
                'urls': {},  # url -> hash mapping
                'queries': {},  # query -> hash mapping
                'metadata': {
                    'last_updated': datetime.now().isoformat(),
                    'total_entries': 0
                }
            }
        except Exception as e:
            self.logger.error(f"Error loading cache index: {str(e)}")
            return {'urls': {}, 'queries': {}, 'metadata': {}}  # Return empty index on error

    def _update_cache_index(self, url: str):
        """
        Update the cache index with domain information.

        Args:
            url (str): The URL being added to the cache.
        """
        # OK. Kept function and docstrings.
        domain = urlparse(url).netloc
        timestamp = datetime.now().isoformat()

        if 'domains' not in self.cache_index:
            self.cache_index['domains'] = {}

        if domain not in self.cache_index['domains']:
            self.cache_index['domains'][domain] = {
                'first_seen': timestamp,
                'last_accessed': timestamp,
                'page_count': 1
            }
        else:
            self.cache_index['domains'][domain]['last_accessed'] = timestamp
            self.cache_index['domains'][domain]['page_count'] += 1

        self._save_cache_index()

    def _get_headers(self) -> Dict:
        """
        Get randomized request headers to mimic different browsers.

        Returns:
            dict: A dictionary of request headers.
        """
        # OK. Kept function and docstrings.
        return {
            'User-Agent': random.choice(self.config.SCRAPER_USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'DNT': '1'  # Do Not Track header
        }

    def get_cache_path(self, url: str, query: str = None) -> str:
        """
        Generate a unique cache file path based on the URL and query, and update the cache index.

        Args:
            url (str): The URL for which to generate the cache path.
            query (str, optional): The search query, if any.  Defaults to None.

        Returns:
            str: The full path to the cache file.
        """
        # OK. Kept function and docstrings.
        cache_key = f"{url}_{query if query else ''}"
        url_hash = hashlib.md5(cache_key.encode()).hexdigest()
        cache_path = os.path.join(self.cache_dir, f"{url_hash}.json")

        # Update cache index
        if url not in self.cache_index['urls']:
            self.cache_index['urls'][url] = {
                'hash': url_hash,
                'queries': {}
            }

        if query:
            self.cache_index['urls'][url]['queries'][query] = {
                'last_accessed': datetime.now().isoformat(),
                'cache_file': cache_path
            }

        # Save updated index
        self._save_cache_index()

        return cache_path

    def _save_cache_index(self):
        """
        Save the cache index to the `self.cache_index_file`.
        """
        # OK. Kept function and docstrings.
        try:
            self.cache_index['metadata']['last_updated'] = datetime.now().isoformat()
            self.cache_index['metadata']['total_entries'] = len(self.cache_index['urls'])

            with open(self.cache_index_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache_index, f, indent=4)
        except Exception as e:
            self.logger.error(f"Error saving cache index: {str(e)}")

    def get_cache_stats(self) -> Dict:
        """
        Get comprehensive cache statistics, including information from the cache index.

        Returns:
            dict: A dictionary containing cache statistics.
        """
        # OK. Kept function and docstrings.
        stats = {
            'total_cached': len(self.cache_index['urls']),
            'domains_cached': len(set(urlparse(url).netloc for url in self.cache_index['urls'].keys())),
            'cache_size_mb': sum(
                os.path.getsize(self.get_cache_path(url))  # Use get_cache_path
                for url in self.cache_index['urls']
                if os.path.exists(self.get_cache_path(url))  # Use get_cache_path
            ) / (1024 * 1024),
            'total_pages_scraped': self.results['pages_scraped'],
            'total_errors': self.results['errors'],
            'last_updated': self.cache_index['metadata']['last_updated'],
            'total_entries': self.cache_index['metadata']['total_entries']
        }
        return stats

    def is_cache_valid(self, cache_path: str, max_age_hours: int = 480) -> bool:
        """
        Check if cached content is still valid based on its age.

        Args:
            cache_path (str): The path to the cache file.
            max_age_hours (int, optional): Maximum age of the cache in hours. Defaults to 480 (20 days).

        Returns:
            bool: True if the cache is valid, False otherwise.
        """
        # OK. Kept function and docstrings.
        if not os.path.exists(cache_path):
            return False

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            cache_time = datetime.fromisoformat(cache_data['timestamp'])
            age = datetime.now() - cache_time
            return age < timedelta(hours=max_age_hours)
        except Exception as e:
            self.logger.error(f"Cache validation error for {cache_path}: {str(e)}")
            return False

    def respect_domain_throttling(self, domain: str) -> bool:
        """
        Implement domain-specific request delays (rate limiting) with comprehensive logging.

        Args:
            domain (str): The domain to check for throttling.

        Returns:
            bool: True if the request can proceed, False if throttling is active.
        """
        # OK. Kept function and docstrings.
        try:
            with self.lock:  # Thread safety for domain access times
                if domain in self.domain_last_access:
                    last_access = self.domain_last_access[domain]
                    time_since_last = time.time() - last_access

                    # Log the time since last access
                    self.logger.debug(f"Time since last access for {domain}: {time_since_last:.2f}s")

                    if time_since_last < self.config.SCRAPER_RATE_LIMIT_DELAY:
                        delay_time = self.config.SCRAPER_RATE_LIMIT_DELAY - time_since_last
                        self.logger.info(
                            f"Rate limiting {domain} - waiting {delay_time:.2f}s "
                            f"(Last access: {time_since_last:.2f}s ago)"
                        )

                        # Update domain stats if available (using .get() for safety)
                        if hasattr(self, 'domain_stats') and domain in self.domain_stats.get('unknown', {}):
                            self.domain_stats['unknown'][domain]['blocks'] = \
                                self.domain_stats['unknown'][domain].get('blocks', 0) + 1

                        time.sleep(delay_time)

                        # Log after delay
                        self.logger.debug(f"Rate limit delay completed for {domain}")

                # Update last access time (even for first access)
                current_time = time.time()
                self.domain_last_access[domain] = current_time

                # Log access update
                self.logger.debug(
                    f"Updated last access time for {domain} to {datetime.fromtimestamp(current_time).isoformat()}"
                )

                return True  # Request can proceed

        except Exception as e:
            error_msg = f"Error in rate limiting for {domain}: {str(e)}"
            self.logger.error(error_msg)

            # In case of error, be conservative and suggest throttling
            return False

    def _is_valid_content(self, text: str) -> bool:
        """
        Comprehensive content quality checks based on configurable parameters.

        Args:
            text (str): The text content to validate.

        Returns:
            bool: True if the content is considered valid, False otherwise.
        """
        # OK. Kept function and docstrings.
        if not text or not text.strip():
            return False

        if len(text) < self.config.SCRAPER_MIN_CONTENT_LENGTH:
            return False

        special_char_ratio = len([c for c in text if not c.isalnum() and not c.isspace()]) / len(text)
        if special_char_ratio > self.config.SCRAPER_MAX_SPECIAL_CHAR_RATIO:
            return False

        words = text.split()
        if not words:
            return False

        avg_word_length = sum(len(word) for word in words) / len(words)
        if avg_word_length < self.config.SCRAPER_MIN_AVG_WORD_LENGTH or avg_word_length > self.config.SCRAPER_MAX_AVG_WORD_LENGTH:
            return False

        return True

    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text content by removing extra whitespace and punctuation.

        Args:
            text (str): The text to clean.

        Returns:
            str: The cleaned text.
        """
        # OK. Kept function and docstrings.
        if not text:
            return ""
        text = ' '.join(text.split())  # Remove extra whitespace
        text = ' '.join(s.strip('.,;') for s in text.split())  # Remove trailing punctuation
        return text.strip()

    def extract_keywords(self, html_content: str, min_length: int = 4, max_length: int = 25, max_keywords: int = 8) -> List[Tuple[str, float]]:
        """
        Extract and score keywords from HTML content based on tag weights.

        Args:
            html_content (str): The HTML content to extract keywords from.
            min_length (int, optional): Minimum keyword length. Defaults to 4.
            max_length (int, optional): Maximum keyword length. Defaults to 25.
            max_keywords (int, optional): Maximum number of keywords to return. Defaults to 8.

        Returns:
            List[Tuple[str, float]]: A list of (keyword, score) tuples, sorted by score in descending order.
        """
        # OK. Kept function and docstrings.
        soup = BeautifulSoup(html_content, 'html.parser')

        # Define tag weights for keyword scoring
        tag_weights = {
            'title': 5,
            'h1': 4,
            'h2': 3,
            'h3': 2,
            'meta[name="keywords"]': 4,
            'meta[name="description"]': 3,
            'strong': 2,
            'b': 2,
            'p': 1
        }

        keyword_scores = defaultdict(float)

        # Extract and score keywords from specific tags
        for tag, weight in tag_weights.items():
            elements = soup.select(tag)  # Use CSS selectors
            for element in elements:
                if tag.startswith('meta'):
                    text = element.get('content', '')
                else:
                    text = element.get_text()

                text = self._clean_text(text)
                words = text.lower().split()

                for word in words:
                    if min_length <= len(word) <= max_length:
                        keyword_scores[word] += weight

        # Sort and limit keywords
        sorted_keywords = sorted(
            keyword_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:max_keywords]

        return sorted_keywords

    def _extract_relevant_text(self, soup: BeautifulSoup, query: str) -> str:
        """
        Extract most relevant text snippets based on query keywords.  Removes common
        HTML elements that are not usually part of the main content.

        Args:
            soup (BeautifulSoup):  The BeautifulSoup object representing the parsed HTML.
            query (str): The search query.

        Returns:
            str: The extracted relevant text, or an empty string if no relevant text is found.
        """
        # OK. Kept function and docstrings.
        for element in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
            element.decompose()  # Remove unwanted elements

        keywords = set(query.lower().split())
        relevant_paragraphs = []

        for p in soup.find_all(['p', 'article', 'section', 'div']):  # Consider various content tags
            text = self._clean_text(p.get_text())
            if text and len(text) > self.config.SCRAPER_MIN_CONTENT_LENGTH:
                text_lower = text.lower()
                keyword_matches = sum(1 for keyword in keywords if keyword in text_lower)
                if keyword_matches > 0 and self._is_valid_content(text):
                    relevant_paragraphs.append((text, keyword_matches))

        if not relevant_paragraphs:
            return ""

        relevant_paragraphs.sort(key=lambda x: x[1], reverse=True)  # Sort by number of keyword matches
        selected_texts = [p[0] for p in relevant_paragraphs[:2]]  # Take top 2 paragraphs
        combined_text = ' '.join(selected_texts)

        # Truncate if necessary, preserving sentence boundaries
        if len(combined_text) > self.config.SCRAPER_EXCERPT_LENGTH:
            truncated = combined_text[:self.config.SCRAPER_EXCERPT_LENGTH]
            last_period = truncated.rfind('.')
            if last_period > 0:
                combined_text = truncated[:last_period + 1]  # Truncate to last full sentence
            else:
                combined_text = truncated + '...'

        return combined_text

    def scrape_url(self, url: str, query: str = None, method: Optional[str] = None) -> str:
        """
        Scrape and analyze content from a URL with domain validation, caching, and
        support for different scraping methods (BeautifulSoup, Selenium, Playwright).

        Args:
            url (str): The URL to scrape.
            query (str, optional):  An optional search query to use for extracting relevant text.
            method (str, optional): The scraping method to use.  Overrides the default method if provided.
                Must be one of 'beautifulsoup', 'selenium', or 'playwright'.

        Returns:
            str: The extracted and formatted content, or an empty string on error.
        """
        # OK. Kept most of the function and docstrings.  Added method parameter and handling.
        try:
            # Early domain validation
            domain = urlparse(url).netloc
            if domain in self.config.SCRAPER_BLOCKED_DOMAINS:
                self.logger.warning(f"Blocked domain access attempt: {domain}")
                with self.lock:
                    self.results['errors'] += 1
                return ""

            # Cache handling
            cached = self.domain_cache.get(url)  # Try to get from the more persistent domain cache
            if cached:
                self.logger.info(f"Cache hit for {url}")
                return cached  # Return cached data directly

            # Domain throttling
            if not self.respect_domain_throttling(domain):
                self.logger.warning(f"Rate limit exceeded for domain: {domain}")
                return ""

            # --- Scraping Method Selection ---
            effective_method = method or self._default_method  # Use provided method, or the default

            if effective_method == self.METHOD_BEAUTIFULSOUP:
                # Fetch content (BeautifulSoup - default)
                try:
                    response = requests.get(
                        url,
                        headers=self._get_headers(),
                        timeout=10,
                        verify=True  # Enable SSL verification
                    )
                    response.raise_for_status()  # Raise HTTPError for bad responses (4xx or 5xx)
                except requests.exceptions.RequestException as e:
                    self.logger.error(f"Request failed for {url}: {str(e)}")
                    return ""

                # Parse content
                soup = BeautifulSoup(response.text, 'html.parser')

            elif effective_method == self.METHOD_SELENIUM:
                # Placeholder for Selenium implementation
                self.logger.warning("Selenium scraping not yet implemented.")
                return ""
            elif effective_method == self.METHOD_PLAYWRIGHT:
                # Placeholder for Playwright implementation
                self.logger.warning("Playwright scraping not yet implemented.")
                return ""
            else:
                self.logger.error(f"Invalid scraping method specified: {effective_method}")
                return ""

            # --- Content Extraction and Processing (Common to all methods) ---

            # Extract relevant content
            content = self._extract_relevant_text(soup, query) if query else ""
            if not content:
                content = self._extract_fallback_content(soup)

            # Validate content
            if not content or not self._is_valid_content(content):
                self.logger.info(f"Invalid or empty content from {url}")
                return ""

            # Process and store keywords
            keywords = self.extract_keywords(response.text)  # Use response.text for keyword extraction
            self._update_keyword_scores(keywords)


            # Format with trust status
            trust_status = "Trusted" if domain in self.config.SCRAPER_TRUSTED_DOMAINS else "General"
            formatted_content = f"Source ({trust_status}): {domain} | {content}"

            # Cache the result
            cache_data = {
                'url': url,
                'content': formatted_content,  # Store the formatted content
                'keywords': keywords,
                'timestamp': datetime.now().isoformat(),
                'trust_status': trust_status,
                'domain': domain
            }

            self.domain_cache.set(url, cache_data)  # Cache the data


            # Update metrics
            with self.lock:  # Protect shared resource
                self.results['pages_scraped'] += 1
            self.logger.info(f"Successfully scraped {url}")
            return formatted_content

        except Exception as e:
            self.logger.error(f"Error scraping {url}: {str(e)}")
            with self.lock:
                self.results['errors'] += 1
            return ""

    def _extract_fallback_content(self, soup: BeautifulSoup) -> str:
        """
        Extract content using a fallback method when query-based extraction fails.
        This method extracts the title and the first few paragraphs of the page.

        Args:
            soup (BeautifulSoup): The BeautifulSoup object representing the parsed HTML.

        Returns:
            str: The extracted fallback content, or an empty string if no suitable content is found.
        """
        # OK. Kept function and docstrings.
        title = self._clean_text(soup.title.string) if soup.title else ""
        content = ""

        for p in soup.find_all('p'):
            text = self._clean_text(p.get_text())
            if text and len(content) < self.config.SCRAPER_EXCERPT_LENGTH:
                content += " " + text
            elif len(content) >= self.config.SCRAPER_EXCERPT_LENGTH:
                break

        content = content.strip()
        if title and content:
             content = f"{title}: {content}" # Combine title and content

        return content[:self.config.SCRAPER_EXCERPT_LENGTH] + "..." if content else "" # Truncate

    def _update_keyword_scores(self, keywords: List[Tuple[str, float]]):
        """
        Update keyword scores in the `results` dictionary with thread safety.

        Args:
            keywords (List[Tuple[str, float]]): A list of (keyword, score) tuples.
        """
        # OK. Kept function and docstrings.
        with self.lock:  # Acquire lock for thread safety
            for keyword, score in keywords:
                self.results['keywords'][keyword] += score

    def google_search(self, query: str, limit: int = 4) -> List[Dict]:
        """
        Perform a Google Custom Search with domain filtering and return a list of results.

        Args:
            query (str): The search query.
            limit (int, optional): The maximum number of results to return. Defaults to 4.

        Returns:
            List[Dict]: A list of dictionaries, each representing a search result.  Each
            dictionary contains 'url', 'domain', 'title', 'snippet', and 'trusted' keys.
        """
        # OK. Kept function and docstrings.
        try:
            search_url = (
                f"https://www.googleapis.com/customsearch/v1"
                f"?key={self.config.GOOGLE_API_KEY}"
                f"&cx={self.config.GOOGLE_SEARCH_ENGINE_ID}"
                f"&q={requests.utils.quote(query)}"  # URL-encode the query
                f"&num={limit * 2}"  # Fetch extra results for filtering
            )
            time.sleep(self.config.SCRAPER_RATE_LIMIT_DELAY) # sleep for the rate limit

            response = requests.get(search_url, headers=self._get_headers())
            logging.info(f"Google Search URL: {search_url}") # Log
            response.raise_for_status()

            results = response.json()
            urls = []
            filtered_domains = []

            for item in results.get('items', []):  # Handle cases where 'items' is missing
                url = item['link']
                domain = urlparse(url).netloc

                # Enhanced domain validation
                is_blocked = (
                    domain in self.config.SCRAPER_BLOCKED_DOMAINS or
                    any(blocked in domain for blocked in self.config.SCRAPER_BLOCKED_DOMAINS)
                )

                if is_blocked:
                    filtered_domains.append(domain)
                    continue

                urls.append({
                    'url': url,
                    'domain': domain,
                    'title': item.get('title', ''),  # Use .get() for safety
                    'snippet': item.get('snippet', ''),
                    'trusted': domain in self.config.SCRAPER_TRUSTED_DOMAINS
                })

            urls.sort(key=lambda x: (not x['trusted']))  # Sort by trusted status (trusted first)

            if filtered_domains:
                self.logger.info(f"Filtered {len(filtered_domains)} blocked domains: {', '.join(filtered_domains)}")

            valid_urls = len([u for u in urls if u['domain'] and u['snippet']]) # Check
            if valid_urls > 0:
                 self.logger.info(f"Found {valid_urls} valid search results for: {query}") # Log

            return urls[:limit]  # Return only the requested number of results

        except Exception as e:
            self.logger.error(f"Google search error: {str(e)}")
            return []
    def gather_articles_parallel(self, query: str, limit: int = 5, method: Optional[str] = None) -> List[str]:
        """
        Gather and analyze articles from multiple sources in parallel using ThreadPoolExecutor.

        Args:
            query (str): The search query.
            limit (int, optional): The maximum number of articles to gather. Defaults to 5.
            method (str, optional):  The scraping method to use.  Overrides the default if provided.

        Returns:
            List[str]: A list of formatted article contents.
        """
        # OK. Kept most of function and docstrings.  Added method parameter and handling.
        self.logger.info(f"Starting parallel article gathering for query: '{query}'")

        # Get search results first
        search_results = self.google_search(query, limit=limit)

        if not search_results:
            self.logger.info("No search results found. Skipping parallel article gathering.")
            return []

        # Track trusted and general counts
        trusted_count = 0
        general_count = 0
        articles = []

        # Define worker function for parallel execution
        def scrape_worker(result):
            nonlocal trusted_count, general_count  # Access outer scope variables
            content = self.scrape_url(result['url'], query, method=method)  # Pass method to scrape_url
            if content:
                with self.lock:  # Thread safety for shared counters
                    if result['trusted']:
                        trusted_count += 1
                    else:
                        general_count += 1
                return content  # Return content if successful
            return None  # Return None if scraping failed

        # Use ThreadPoolExecutor for parallel processing
        with ThreadPoolExecutor(max_workers=max(1, min(self.max_workers, len(search_results)))) as executor:
            # Map the worker function to all search results
            future_to_url = {executor.submit(scrape_worker, result): result for result in search_results}

            # Collect results as they complete
            for future in concurrent.futures.as_completed(future_to_url):
                try:
                    content = future.result()  # Get the result (or exception)
                    if content:
                        articles.append(content)
                        # Stop if we've reached the limit
                        if len(articles) >= limit:
                            # Cancel remaining futures
                            for f in future_to_url:
                                if not f.done():
                                    f.cancel()
                            break  # Exit the loop
                except Exception as e:
                    self.logger.error(f"Error in worker thread: {str(e)}")

        if articles:
             self.logger.info(f"Parallel collection complete: {trusted_count} trusted and {general_count} general articles") # Log
             self._save_cache_info() # Save

        return articles

    # Original method for backward compatibility.  Kept.
    def gather_articles(self, query: str, limit: int = 5, method: Optional[str] = None) -> List[str]:
        """
        Gather and analyze articles from multiple sources.
        Maintains the original interface but uses parallel processing internally.

        Args:
            query (str): Search query
            limit (int, optional): Maximum number of articles to gather. Defaults to 5.
            method (str, optional):  The scraping method to use.

        Returns:
            List[str]: List of formatted article contents
        """
        # Delegate to the parallel version, passing the method
        return self.gather_articles_parallel(query, limit, method)

    def _save_cache_info(self):
        """Save detailed cache information to `self.cache_file`."""
        # OK. Kept function and docstrings.
        cache_info = {
            'timestamp': datetime.now().isoformat(),
            'total_cached_urls': len(self.cache),
            'total_keywords': len(self.results['keywords']),
            'top_keywords': sorted(
                self.results['keywords'].items(),
                key=lambda x: x[1],
                reverse=True
            )[:20],
            'cache_entries': [{
                'url': url.split('_')[0],  # Extract original URL
                'timestamp': data[0],      # Assuming timestamp is first in data
                'content_length': len(data[1]) # and content is second
            } for url, data in self.cache.items()]
        }

        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_info, f, indent=4)