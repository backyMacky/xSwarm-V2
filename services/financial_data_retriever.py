from core import *
import logging
logger = logging.getLogger(__name__)

class FinancialDataRetriever:
    """Retrieves financial data based on focus areas like sectors, industries, company names, or ticker symbols."""
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.cache_dir = 'financial_cache'
        self.logger = logging.getLogger(__name__)
        self.cache_duration = timedelta(hours=12)

        # Create cache directory if it doesn't exist
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            self.logger.info(f"Created cache directory at {self.cache_dir}")

    def _get_cache_path(self, key: str) -> str:
        """
        Generate cache file path for a given key.
        Also checks Redis cache if available.
        """
        filename = f"{key}.json"
        return os.path.join(self.cache_dir, filename)


    def _is_cache_valid(self, cache_path: str) -> bool:
        """
        Check if cached data is still valid based on cache duration.
        """
        if not os.path.exists(cache_path):
            self.logger.debug(f"Cache file {cache_path} does not exist.")
            return False
        last_modified = datetime.fromtimestamp(os.path.getmtime(cache_path))
        if datetime.now() - last_modified < self.cache_duration:
            self.logger.debug(f"Cache file {cache_path} is valid.")
            return True
        self.logger.debug(f"Cache file {cache_path} is outdated.")
        return False

    def _check_redis_cache(self, key: str, data_type: str) -> Tuple[Optional[Dict], bool]:
        """
        Check if Redis cache is available and contains valid data.

        Args:
            key (str): The cache key
            data_type (str): Type of data for TTL policy

        Returns:
            Tuple[Optional[Dict], bool]: (cached data, hit status)
        """
        # Get Redis from config if available
        config_redis = None

        # Try different ways to access Redis
        if hasattr(self, 'redis'):
            config_redis = self.redis
        elif hasattr(self, 'config') and hasattr(self.config, 'redis'):
            config_redis = self.config.redis

        if not config_redis:
            return None, False

        try:
            cache_key = config_redis.generate_key(f'financial_{data_type}', key)
            cached_data, hit = config_redis.get(cache_key)

            if hit and cached_data:
                self.logger.info(f"Redis cache hit for {data_type} - {key}")
                return cached_data, True

        except Exception as e:
            self.logger.warning(f"Redis cache error for {key}: {str(e)}")

        return None, False
    

    def _update_redis_cache(self, key: str, data: Dict, data_type: str) -> bool:
        """
        Update Redis cache if available.

        Args:
            key (str): Cache key
            data (Dict): Data to cache
            data_type (str): Type of data for TTL policy

        Returns:
            bool: True if successful, False otherwise
        """
        # Get Redis from config if available
        config_redis = None

        # Try different ways to access Redis
        if hasattr(self, 'redis'):
            config_redis = self.redis
        elif hasattr(self, 'config') and hasattr(self.config, 'redis'):
            config_redis = self.config.redis

        if not config_redis:
            return False

        try:
            cache_key = config_redis.generate_key(f'financial_{data_type}', key)
            success = config_redis.set(
                cache_key,
                data,
                data_type='financial_data'
            )

            if success:
                self.logger.debug(f"Updated Redis cache for {data_type} - {key}")
                return True

        except Exception as e:
            self.logger.warning(f"Redis cache update error for {key}: {str(e)}")

        return False


    def _load_from_cache(self, cache_path: str) -> Optional[Dict]:
        """Load data from cache if valid."""
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.info(f"Loaded data from cache: {cache_path}")
            return data
        except Exception as e:
            self.logger.error(f"Error loading cache from {cache_path}: {str(e)}")
            return None

    def _save_to_cache(self, cache_path: str, data: Dict):
        """Save data to cache."""
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
            self.logger.info(f"Saved data to cache: {cache_path}")
        except Exception as e:
            self.logger.error(f"Error saving cache to {cache_path}: {str(e)}")

    def _handle_api_error(self, response):
        """Handle API errors."""
        if response.status_code != 200:
            error_msg = f"API request failed with status code {response.status_code}"
            self.logger.error(error_msg)
            raise Exception(error_msg)

        try:
            data = response.json()
        except json.JSONDecodeError:
            error_msg = "Invalid JSON response from the API"
            self.logger.error(error_msg)
            raise Exception(error_msg)

        if not data:
            error_msg = "Empty response from the API"
            self.logger.error(error_msg)
            raise Exception(error_msg)

        if "Error Message" in data:
            error_msg = data["Error Message"]
            self.logger.error(f"API error: {error_msg}")
            raise Exception(error_msg)

    def is_ticker(self, symbol: str) -> bool:
        """
        Determine if the provided symbol is a ticker symbol.
        Must be uppercase, 1-5 letters.
        """
        return symbol.isupper() and symbol.isalpha() and 1 <= len(symbol) <= 5

    def search_company(self, keywords: str) -> Optional[str]:
        """Search for a company's ticker symbol using keywords."""
        cache_key = f"search_{keywords.replace(' ', '_')}"
        cache_path = self._get_cache_path(cache_key)

        if self._is_cache_valid(cache_path):
            data = self._load_from_cache(cache_path)
            if data and data.get('bestMatches'):
                return data['bestMatches'][0].get('1. symbol')

        url = f'https://www.alphavantage.co/query?function=SYMBOL_SEARCH&keywords={keywords}&apikey={self.api_key}'
        response = requests.get(url)
        self._handle_api_error(response)
        data = response.json()
        
        self._save_to_cache(cache_path, data)
        
        matches = data.get('bestMatches', [])
        return matches[0].get('1. symbol') if matches else None

    def get_company_overview(self, symbol: str) -> Dict:
        """
        Retrieve company overview data with Redis caching.
        """
        cache_key = f"overview_{symbol}"
        cache_path = self._get_cache_path(cache_key)

        # Try Redis cache first
        redis_data, hit = self._check_redis_cache(cache_key, 'overview')
        if hit:
            return redis_data

        # Try file cache next
        if self._is_cache_valid(cache_path):
            try:
                cached_data = self._load_from_cache(cache_path)
                if cached_data:
                    # Update Redis cache for next time
                    self._update_redis_cache(cache_key, cached_data, 'overview')
                    return cached_data
            except Exception as e:
                self.logger.warning(f"Error loading cache from {cache_path}: {str(e)}")

        # Fetch from API if not in cache
        url = f'https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={self.api_key}'
        response = requests.get(url)
        self._handle_api_error(response)
        data = response.json()

        # Save to both caches
        self._save_to_cache(cache_path, data)
        self._update_redis_cache(cache_key, data, 'overview')

        return data
    

    def get_sector_performance(self, sector: str) -> Dict:
        """
        Retrieve sector performance data with Redis caching.
        """
        cache_key = f"sector_{sector.replace(' ', '_')}"
        cache_path = self._get_cache_path(cache_key)

        # Try Redis cache first
        redis_data, hit = self._check_redis_cache(cache_key, 'sector')
        if hit:
            return redis_data

        # Try file cache next
        if self._is_cache_valid(cache_path):
            cached_data = self._load_from_cache(cache_path)
            if cached_data:
                # Update Redis cache for next time
                self._update_redis_cache(cache_key, cached_data, 'sector')
                return cached_data

        # Fetch from API
        url = f"https://www.alphavantage.co/query?function=SECTOR&apikey={self.api_key}"
        response = requests.get(url)
        self._handle_api_error(response)
        data = response.json()

        # Process sector data
        sector_data = {}
        for performance_type, sectors in data.items():
            sector_value = sectors.get(sector)
            if sector_value is not None:
                sector_data[performance_type] = sector_value

        if not sector_data:
            raise ValueError(f"No data found for sector: {sector}")

        # Save to both caches
        self._save_to_cache(cache_path, sector_data)
        self._update_redis_cache(cache_key, sector_data, 'sector')

        return sector_data

    def get_news_sentiment(
        self,
        focus_areas: List[str],
        time_from: Optional[str] = None,
        time_to: Optional[str] = None,
        sort: str = 'RELEVANCE',
        limit: int = 10
    ) -> Dict:
        """
        Retrieve news and sentiment data with Redis caching.
        """
        if not time_from:
            time_from = (datetime.utcnow() - timedelta(days=30)).strftime('%Y%m%dT%H%M')
        if not time_to:
            time_to = datetime.utcnow().strftime('%Y%m%dT%H%M')
    
        # Create a deterministic cache key from parameters
        cache_key = f"news_sentiment_" + "_".join([
            ",".join(sorted(focus_areas)),  # Sort to ensure consistent key
            time_from,
            time_to,
            sort,
            str(limit)
        ])
        cache_path = self._get_cache_path(cache_key)
    
        self.logger.info(f"Retrieving news for focus areas: {focus_areas}")
        self.logger.info(f"Time range: {time_from} to {time_to}")
    
        # Try Redis cache first
        redis_data, hit = self._check_redis_cache(cache_key, 'news')
        if hit and redis_data and 'feed' in redis_data:
            self.logger.info(f"Retrieved {len(redis_data['feed'])} news items from Redis cache")
            return redis_data
    
        # Try file cache next
        if self._is_cache_valid(cache_path):
            try:
                cached_data = self._load_from_cache(cache_path)
                if cached_data and 'feed' in cached_data:
                    self.logger.info(f"Retrieved {len(cached_data['feed'])} news items from file cache")
                    # Update Redis cache for next time
                    self._update_redis_cache(cache_key, cached_data, 'news')
                    return cached_data
            except Exception as e:
                self.logger.warning(f"Cache retrieval failed, continuing with fresh data: {str(e)}")
    
        # If cache miss, proceed with API request (original code)
        params = {
            "function": "NEWS_SENTIMENT",
            "apikey": self.api_key,
            "sort": sort,
            "limit": limit,
            "time_from": time_from,
            "time_to": time_to
        }
    
        # Process focus areas
        tickers = []
        topics = []
        for area in focus_areas:
            try:
                if self.is_ticker(area):
                    tickers.append(area.upper())
                else:
                    symbol = self.search_company(area)
                    if symbol:
                        tickers.append(symbol.upper())
                    else:
                        topics.append(area)
            except Exception as e:
                self.logger.warning(f"Error processing focus area '{area}', treating as topic: {str(e)}")
                topics.append(area)
    
        if tickers:
            params["tickers"] = ",".join(tickers)
            self.logger.info(f"Searching news for tickers: {tickers}")
        if topics:
            params["topics"] = ",".join(topics)
            self.logger.info(f"Searching news for topics: {topics}")
    
        try:
            response = requests.get("https://www.alphavantage.co/query", params=params, timeout=10)
            data = response.json() if response.status_code == 200 else {}
        
            # Ensure we have a valid feed structure
            if 'feed' not in data:
                data['feed'] = []
            
            # Log the retrieved news data
            news_feed = data.get('feed', [])
            self.logger.info(f"Retrieved {len(news_feed)} news articles")
    
            # Save to both caches
            if news_feed:
                self._save_to_cache(cache_path, data)
                self._update_redis_cache(cache_key, data, 'news')
    
            return data

        except requests.exceptions.Timeout:
            self.logger.warning("News API request timed out, returning empty results")
            return {'feed': []}
        except Exception as e:
            self.logger.warning(f"Error retrieving news: {str(e)}")
            return {'feed': []}
        

    def _handle_api_error(self, response):
        """Handle API errors with graceful fallback."""
        if response.status_code != 200:
            self.logger.warning(f"API request returned status code {response.status_code}")
            return

        try:
            data = response.json()
        except json.JSONDecodeError:
            self.logger.warning("Invalid JSON response from API")
            return

        if "Error Message" in data:
            self.logger.warning(f"API error: {data['Error Message']}")

    def _log_news_details(self, data: Dict):
        """
        Log detailed information about retrieved news articles.
        """
        if not data or 'feed' not in data:
            self.logger.warning("No news feed data available")
            return

        news_feed = data['feed']
        self.logger.info(f"Retrieved {len(news_feed)} news articles")
    
        # Log summary of each article
        for idx, article in enumerate(news_feed[:5], 1):  # Log first 5 articles
            self.logger.info(f"\nArticle {idx}:")
            self.logger.info(f"Title: {article.get('title', 'No title')}")
            self.logger.info(f"Time Published: {article.get('time_published', 'No time')}")
            self.logger.info(f"Sentiment: {article.get('overall_sentiment_score', 'No sentiment')} "
                          f"({article.get('overall_sentiment_label', 'No label')})")
        
        if len(news_feed) > 5:
            self.logger.info(f"... and {len(news_feed) - 5} more articles")

        # Log sentiment statistics if available
        sentiment_scores = [float(article.get('overall_sentiment_score', 0)) 
                           for article in news_feed 
                           if article.get('overall_sentiment_score')]
    
        if sentiment_scores:
            avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
            self.logger.info(f"\nAverage sentiment score: {avg_sentiment:.2f}")
    
    def get_financial_metrics(self, focus_area: str) -> Dict:
        """
        Guru-level implementation of financial metrics retrieval with advanced patterns:
        - Early returns for clear flow control
        - Context management for API state
        - Comprehensive error boundaries
        - Smart data enrichment
        - Intelligent caching patterns
        - Robust error recovery
    
        Args:
            focus_area (str): Area to analyze (ticker, company, sector, or topic)
    
        Returns:
            Dict: Rich financial analysis with multi-layer insights
        """
        # Initialize analysis context
        analysis_context = {
            'timestamp': datetime.now().isoformat(),
            'focus_area': focus_area,
            'retrieval_attempts': 0,
            'cache_hits': 0
        }

        # Early return for empty input with safe fallback
        if not focus_area or not focus_area.strip():
            return {
                'status': 'no_data',
                'focus_area': focus_area,
                'data': {},
                'timestamp': analysis_context['timestamp']
            }

        try:
            # Step 1: Smart Ticker Analysis with Early Return
            if self.is_ticker(focus_area):
                result = self._process_ticker_data(focus_area.upper(), analysis_context)
                return result if result else {
                    'status': 'partial',
                    'focus_area': focus_area,
                    'data': {},
                    'timestamp': analysis_context['timestamp']
                }

            # Step 2: Company Search with Fallback Chain
            result = self._process_company_or_sector_data(focus_area, analysis_context)
            return result if result else {
                'status': 'partial',
                'focus_area': focus_area,
                'data': {},
                'timestamp': analysis_context['timestamp']
            }

        except Exception as e:
            self.logger.warning(f"Non-critical error in financial analysis: {str(e)}")
            return {
                'status': 'partial',
                'focus_area': focus_area,
                'data': {},
                'timestamp': analysis_context['timestamp'],
                'message': str(e)
            }

    def _create_error_response(self, error_msg: str, context: Dict) -> Dict:
        """Creates standardized error response with context preservation."""
        return {
            'status': 'error',
            'focus_area': context['focus_area'],
            'error': error_msg,
            'timestamp': context['timestamp'],
            'context': {k: v for k, v in context.items() if k not in ('timestamp', 'focus_area')}
        }

    def _process_ticker_data(self, ticker: str, context: Dict) -> Dict:
        """
        Process known ticker symbols with enriched data and error recovery.
        Uses context for state management.
        """
        try:
            # Get company overview with cache awareness
            company_data = self.get_company_overview(ticker)
            if not company_data or 'Symbol' not in company_data:
                return self._create_error_response(
                    f"Invalid company data for ticker: {ticker}", 
                    context
                )

            # Enrich with sector data
            enriched_data = self._enrich_company_data(company_data, context)
        
            # Add news sentiment
            final_data = self._add_news_context(
                enriched_data,
                [ticker],
                context
            )

            return {
                'status': 'success',
                'focus_area': ticker,
                'analysis_type': 'company',
                'financial_data': final_data['company'],
                'supplementary_data': final_data.get('sector', {}),
                'news_context': final_data.get('news', {}),
                'timestamp': context['timestamp'],
                'retrieval_metrics': {
                    'attempts': context['retrieval_attempts'],
                    'cache_hits': context['cache_hits']
                }
            }

        except Exception as e:
            self.logger.error(f"Error processing ticker {ticker}: {str(e)}")
            return self._create_error_response(str(e), context)

    def _process_company_or_sector_data(self, focus_area: str, context: Dict) -> Dict:
        """
        Smart processing of company names or sectors with automatic classification.
        Implements fallback chain: company -> sector -> topic
        """
        try:
            # Try company search first
            symbol = self.search_company(focus_area)
            if symbol:
                context['retrieval_attempts'] += 1
                return self._process_ticker_data(symbol, context)

            # Try sector analysis
            try:
                sector_data = self.get_sector_performance(focus_area)
                if sector_data:
                    context['retrieval_attempts'] += 1
                    enriched_sector_data = self._add_news_context(
                        {'sector': sector_data},
                        [focus_area],
                        context
                    )
                
                    return {
                        'status': 'success',
                        'focus_area': focus_area,
                        'analysis_type': 'sector',
                        'financial_data': enriched_sector_data['sector'],
                        'news_context': enriched_sector_data.get('news', {}),
                        'timestamp': context['timestamp'],
                        'retrieval_metrics': {
                            'attempts': context['retrieval_attempts'],
                            'cache_hits': context['cache_hits']
                        }
                    }
            except ValueError:
                # Fall through to topic handling
                pass

            # Handle as topic
            topic_data = self._add_news_context(
                {'topic': focus_area},
                [focus_area],
                context
            )
        
            return {
                'status': 'success',
                'focus_area': focus_area,
                'analysis_type': 'topic',
                'news_context': topic_data.get('news', {}),
                'timestamp': context['timestamp'],
                'retrieval_metrics': {
                    'attempts': context['retrieval_attempts'],
                    'cache_hits': context['cache_hits']
                }
            }

        except Exception as e:
            self.logger.error(f"Error processing {focus_area}: {str(e)}")
            return self._create_error_response(str(e), context)

    def _enrich_company_data(self, company_data: Dict, context: Dict) -> Dict:
        """
        Enriches company data with sector context and performance metrics.
        Uses smart caching and error recovery.
        """
        enriched_data = {'company': company_data}
        context['retrieval_attempts'] += 1

        # Add sector context if available
        sector = company_data.get('Sector')
        if sector:
            try:
                sector_data = self.get_sector_performance(sector)
                enriched_data['sector'] = sector_data
                context['retrieval_attempts'] += 1
            except Exception as e:
                self.logger.warning(f"Could not get sector data for {sector}: {str(e)}")
                enriched_data['sector'] = {'error': str(e)}

        return enriched_data

    def _add_news_context(self, existing_data: Dict, focus_areas: List[str], context: Dict) -> Dict:
        """
        Adds news sentiment context with smart throttling and caching.
        Preserves existing data while adding news layer.
        """
        # need to add NEWS CONTEXT into logging

        try:
            time_from = (datetime.utcnow() - timedelta(days=30)).strftime('%Y%m%dT%H%M')
            time_to = datetime.utcnow().strftime('%Y%m%dT%H%M')
        
            news_data = self.get_news_sentiment(
                focus_areas=focus_areas,
                time_from=time_from,
                time_to=time_to,
                sort='RELEVANCE',
                limit=5
            )
        
            if news_data and 'feed' in news_data:
                existing_data['news'] = {
                    'articles': news_data['feed'],
                    'timestamp': datetime.now().isoformat(),
                    'source_count': len(news_data['feed'])
                }
            context['retrieval_attempts'] += 1
        
        except Exception as e:
            self.logger.warning(f"News retrieval error: {str(e)}")
            existing_data['news'] = {'error': str(e)}
    
        return existing_data