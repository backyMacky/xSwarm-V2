from core import *
from services.domain_cache import DomainCache
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
import threading  # Add this import

class WebScraper:
    """Enhanced web scraping with smart caching, content analysis and trusted source handling"""
    
    def __init__(self, config):
        self.config = config
        self.domain_cache = DomainCache(config)

        self.cache = {}
        self.domain_last_access = {}
        
        # Create logs and cache directories
        self.logs_dir = 'scraper_logs'
        self.cache_dir = 'scraper_cache'
        for directory in [self.logs_dir, self.cache_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory)
        
        # Initialize logging
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.log_file = os.path.join(self.logs_dir, f'scraper_log_{timestamp}.txt')
        self.cache_file = os.path.join(self.logs_dir, f'cache_info_{timestamp}.json')

        # Cache index
        self.cache_index_file = os.path.join(self.cache_dir, 'cache_index.json')
        self.cache_index = self._load_cache_index()
        
        # Set up logging
        self.logger = logging.getLogger(__name__)
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(file_handler)
        
        # Initialize results storage
        self.results = {
            'pages_scraped': 0,
            'errors': 0,
            'keywords': defaultdict(float),
            'url_data': {}
        }
        
        # Add parallel processing configuration
        self.max_workers = getattr(config, 'SCRAPER_MAX_WORKERS', 5)
        
        # Add threading lock for thread safety
        self.lock = threading.RLock()

    # Most of the original methods remain the same
    def _load_cache_index(self):
        """Load or create cache index"""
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
            return {'urls': {}, 'queries': {}, 'metadata': {}}
            
    def _update_cache_index(self, url: str):
        """Update cache index with domain information"""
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

    def _get_headers(self):
        """Get randomized request headers"""
        return {
            'User-Agent': random.choice(self.config.SCRAPER_USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'DNT': '1'
        }

    def get_cache_path(self, url, query=None):
        """Generate unique cache file path based on URL and query with indexing"""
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
        """Save cache index to file"""
        try:
            self.cache_index['metadata']['last_updated'] = datetime.now().isoformat()
            self.cache_index['metadata']['total_entries'] = len(self.cache_index['urls'])
            
            with open(self.cache_index_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache_index, f, indent=4)
        except Exception as e:
            self.logger.error(f"Error saving cache index: {str(e)}")

    def get_cache_stats(self) -> dict:
        """Get comprehensive cache statistics - enhanced with index info"""
        stats = {
            'total_cached': len(self.cache_index['urls']),
            'domains_cached': len(set(urlparse(url).netloc for url in self.cache_index['urls'].keys())),
            'cache_size_mb': sum(
                os.path.getsize(self.get_cache_path(url)) 
                for url in self.cache_index['urls']
                if os.path.exists(self.get_cache_path(url))
            ) / (1024 * 1024),
            'total_pages_scraped': self.results['pages_scraped'],
            'total_errors': self.results['errors'],
            'last_updated': self.cache_index['metadata']['last_updated'],
            'total_entries': self.cache_index['metadata']['total_entries']
        }
        return stats

    def is_cache_valid(self, cache_path, max_age_hours=480):
        """Check if cached content is still valid"""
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
        Implement domain-specific request delays with comprehensive logging.
    
        Args:
            domain (str): The domain to check for throttling
        
        Returns:
            bool: True if request can proceed, False if throttling is active
        """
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
                    
                        # Update domain stats if available
                        if hasattr(self, 'domain_stats') and domain in self.domain_stats.get('unknown', {}):
                            self.domain_stats['unknown'][domain]['blocks'] = \
                                self.domain_stats['unknown'][domain].get('blocks', 0) + 1
                    
                        time.sleep(delay_time)
                    
                        # Log after delay
                        self.logger.debug(f"Rate limit delay completed for {domain}")
                    
                # Update last access time
                current_time = time.time()
                self.domain_last_access[domain] = current_time
            
                # Log access update
                self.logger.debug(
                    f"Updated last access time for {domain} to {datetime.fromtimestamp(current_time).isoformat()}"
                )
            
                return True

        except Exception as e:
            error_msg = f"Error in rate limiting for {domain}: {str(e)}"
            self.logger.error(error_msg)
            
            # In case of error, be conservative and suggest throttling
            return False

    def _is_valid_content(self, text: str) -> bool:
        """Comprehensive content quality checks"""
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
        """Clean and normalize text content"""
        if not text:
            return ""
        text = ' '.join(text.split())
        text = ' '.join(line.strip() for line in text.splitlines() if line.strip())
        text = ' '.join(s.strip('.,;') for s in text.split())
        return text.strip()

    def extract_keywords(self, html_content, min_length=4, max_length=25, max_keywords=8):
        """Extract and score keywords from HTML content"""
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
            elements = soup.select(tag)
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
        """Extract most relevant text snippets based on query keywords"""
        for element in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
            element.decompose()

        keywords = set(query.lower().split())
        relevant_paragraphs = []
        
        for p in soup.find_all(['p', 'article', 'section', 'div']):
            text = self._clean_text(p.get_text())
            if text and len(text) > self.config.SCRAPER_MIN_CONTENT_LENGTH:
                text_lower = text.lower()
                keyword_matches = sum(1 for keyword in keywords if keyword in text_lower)
                if keyword_matches > 0 and self._is_valid_content(text):
                    relevant_paragraphs.append((text, keyword_matches))
        
        if not relevant_paragraphs:
            return ""
            
        relevant_paragraphs.sort(key=lambda x: x[1], reverse=True)
        selected_texts = [p[0] for p in relevant_paragraphs[:2]]
        combined_text = ' '.join(selected_texts)

        if len(combined_text) > self.config.SCRAPER_EXCERPT_LENGTH:
            truncated = combined_text[:self.config.SCRAPER_EXCERPT_LENGTH]
            last_period = truncated.rfind('.')
            if last_period > 0:
                combined_text = truncated[:last_period + 1]
            else:
                combined_text = truncated + '...'
        
        return combined_text

    def scrape_url(self, url: str, query: str = None) -> str:
        """Scrape and analyze content from a URL with domain validation and caching"""
        try:
            # Early domain validation
            domain = urlparse(url).netloc
            if domain in self.config.SCRAPER_BLOCKED_DOMAINS:
                self.logger.warning(f"Blocked domain access attempt: {domain}")
                with self.lock:
                    self.results['errors'] += 1
                return ""

            # Cache handling
            cached = self.domain_cache.get(url)
            if cached:
                self.logger.info(f"Cache hit for {url}")
                return cached

            # Domain throttling
            if not self.respect_domain_throttling(domain):
                self.logger.warning(f"Rate limit exceeded for domain: {domain}")
                return ""

            # Fetch content
            try:
                response = requests.get(
                    url, 
                    headers=self._get_headers(), 
                    timeout=10,
                    verify=True
                )
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                self.logger.error(f"Request failed for {url}: {str(e)}")
                return ""

            # Parse content
            soup = BeautifulSoup(response.text, 'html.parser')
        
            # Extract relevant content
            content = self._extract_relevant_text(soup, query) if query else ""
            if not content:
                content = self._extract_fallback_content(soup)
        
            # Validate content
            if not content or not self._is_valid_content(content):
                self.logger.info(f"Invalid or empty content from {url}")
                return ""

            # Process and store keywords
            keywords = self.extract_keywords(response.text)
            self._update_keyword_scores(keywords)
        
            # Format with trust status
            trust_status = "Trusted" if domain in self.config.SCRAPER_TRUSTED_DOMAINS else "General"
            formatted_content = f"Source ({trust_status}): {domain} | {content}"

            # Cache result
            cache_data = {
                'url': url,
                'content': formatted_content,
                'keywords': keywords,
                'timestamp': datetime.now().isoformat(),
                'trust_status': trust_status,
                'domain': domain
            }

            self.domain_cache.set(url, cache_data)
        
            # Update metrics
            with self.lock:
                self.results['pages_scraped'] += 1
            self.logger.info(f"Successfully scraped {url}")
        
            return formatted_content

        except Exception as e:
            self.logger.error(f"Error scraping {url}: {str(e)}")
            with self.lock:
                self.results['errors'] += 1
            return ""

    def _extract_fallback_content(self, soup: BeautifulSoup) -> str:
        """Extract content using fallback method when query-based extraction fails"""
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
            content = f"{title}: {content}"
        
        return content[:self.config.SCRAPER_EXCERPT_LENGTH] + "..." if content else ""

    def _update_keyword_scores(self, keywords: List[Tuple[str, float]]):
        """Update keyword scores in results with thread safety"""
        with self.lock:
            for keyword, score in keywords:
                self.results['keywords'][keyword] += score

    def google_search(self, query: str, limit: int = 4) -> list:
        """Perform Google Custom Search with domain filtering"""
        try:
            search_url = (
                f"https://www.googleapis.com/customsearch/v1"
                f"?key={self.config.GOOGLE_API_KEY}"
                f"&cx={self.config.GOOGLE_SEARCH_ENGINE_ID}"
                f"&q={requests.utils.quote(query)}"
                f"&num={limit * 2}"
            )
            
            response = requests.get(search_url, headers=self._get_headers())
            logging.info(f"Google Search URL: {search_url}")
            response.raise_for_status()
            
            results = response.json()
            urls = []
            filtered_domains = []
            
            for item in results.get('items', []):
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
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'trusted': domain in self.config.SCRAPER_TRUSTED_DOMAINS
                })
            
            urls.sort(key=lambda x: (not x['trusted']))
            
            if filtered_domains:
                self.logger.info(f"Filtered {len(filtered_domains)} blocked domains: {', '.join(filtered_domains)}")
        
            valid_urls = len([u for u in urls if u['domain'] and u['snippet']])
            if valid_urls > 0:
                self.logger.info(f"Found {valid_urls} valid search results for: {query}")
            
            return urls[:limit]
            
        except Exception as e:
            self.logger.error(f"Google search error: {str(e)}")
            return []

    def gather_articles_parallel(self, query: str, limit: int = 5) -> list:
        """
        Gather and analyze articles from multiple sources in parallel.
        
        Args:
            query (str): Search query
            limit (int, optional): Maximum number of articles to gather
            
        Returns:
            list: List of formatted article contents
        """
        self.logger.info(f"Starting parallel article gathering for query: '{query}'")
        
        # Get search results first
        search_results = self.google_search(query, limit=limit)
        
        # Track trusted and general counts for logging
        trusted_count = 0
        general_count = 0
        articles = []
        
        # Define worker function for parallel execution
        def scrape_worker(result):
            nonlocal trusted_count, general_count
            content = self.scrape_url(result['url'], query)
            if content:
                with self.lock:
                    if result['trusted']:
                        trusted_count += 1
                    else:
                        general_count += 1
                return content
            return None
        
        # Use ThreadPoolExecutor for parallel processing
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(search_results))) as executor:
            # Map the worker function to all search results
            future_to_url = {executor.submit(scrape_worker, result): result for result in search_results}
            
            # Collect results as they complete
            for future in concurrent.futures.as_completed(future_to_url):
                try:
                    content = future.result()
                    if content:
                        articles.append(content)
                        
                        # Stop if we have enough articles
                        if len(articles) >= limit:
                            # Cancel remaining futures
                            for f in future_to_url:
                                if not f.done():
                                    f.cancel()
                            break
                except Exception as e:
                    self.logger.error(f"Error in worker thread: {str(e)}")
        
        if articles:
            self.logger.info(f"Parallel collection complete: {trusted_count} trusted and {general_count} general articles")
            self._save_cache_info()
        
        return articles

    # Original method for backward compatibility
    def gather_articles(self, query: str, limit: int = 5) -> list:
        """
        Gather and analyze articles from multiple sources.
        Maintains the original interface but uses parallel processing internally.
        
        Args:
            query (str): Search query
            limit (int, optional): Maximum number of articles to gather
            
        Returns:
            list: List of formatted article contents
        """
        return self.gather_articles_parallel(query, limit)

    def _save_cache_info(self):
        """Save detailed cache information"""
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
                'url': url.split('_')[0],
                'timestamp': data[0],
                'content_length': len(data[1])
            } for url, data in self.cache.items()]
        }
        
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_info, f, indent=4)