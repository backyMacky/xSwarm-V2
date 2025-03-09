"""
Module: financial_data_retriever.py

Overview:
This module implements the FinancialDataRetriever class, which provides functionality to fetch, cache, 
and analyze financial data from external APIs. It serves as a key component for financial intelligence
in the AI Business Analyzer Pro platform.

Key functionalities include:
- Retrieving company overviews, financial metrics, and stock data using ticker symbols
- Fetching sector performance data for industry-specific analysis
- Analyzing news sentiment related to companies, sectors, or other financial entities
- Intelligent caching system with time-based invalidation to minimize API calls
- Error handling and graceful degradation when API services are unavailable
- Enhanced contextual analysis by combining multiple data sources

The class uses a combination of direct API queries and cached responses for efficiency, with
cache invalidation based on configurable timeframes (default 12 hours). It supports 
various financial data types including company fundamentals, market performance metrics,
and news sentiment analysis.

Integration points:
- Works alongside the WebScraper to enrich web content with financial data
- Provides data to the Agent System for financial reasoning in business analysis
- Feeds the Business Analyzer with quantitative financial metrics

Usage:
    retriever = FinancialDataRetriever(api_key="your_api_key")
    company_data = retriever.get_company_overview("AAPL")
    sector_data = retriever.get_sector_performance("Technology")
    news = retriever.get_news_sentiment(["AAPL", "Technology"])
"""

from core import *
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class FinancialDataRetriever:
    """Retrieves financial data based on focus areas like sectors, industries, company names, or ticker symbols."""
    def __init__(self, api_key: str, config=None):
        self.api_key = api_key
        # Get storage directory from Config if available
        if config and hasattr(config, 'LOGS_DIR'):
            storage_dir = os.path.dirname(config.LOGS_DIR)
            self.cache_dir = os.path.join(storage_dir, 'financial_cache')
        else:
            self.cache_dir = os.path.join('storage', 'financial_cache')
        self.logger = logging.getLogger(__name__)
        self.cache_duration = timedelta(hours=12)
        self._executor = ThreadPoolExecutor(max_workers=5)

        # Create cache directory if it doesn't exist
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            self.logger.info(f"Created cache directory at {self.cache_dir}")

    def _get_cache_path(self, key: str) -> str:
        """Generate cache file path for a given key."""
        filename = f"{key}.json"
        return os.path.join(self.cache_dir, filename)

    def _is_cache_valid(self, cache_path: str) -> bool:
        """Check if cached data is still valid based on cache duration."""
        if not os.path.exists(cache_path):
            self.logger.debug(f"Cache file {cache_path} does not exist.")
            return False
        last_modified = datetime.fromtimestamp(os.path.getmtime(cache_path))
        if datetime.now() - last_modified < self.cache_duration:
            self.logger.debug(f"Cache file {cache_path} is valid.")
            return True
        self.logger.debug(f"Cache file {cache_path} is outdated.")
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
        """Retrieve company overview data."""
        cache_key = f"overview_{symbol}"
        cache_path = self._get_cache_path(cache_key)

        if self._is_cache_valid(cache_path):
            return self._load_from_cache(cache_path)

        url = f'https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={self.api_key}'
        response = requests.get(url)
        self._handle_api_error(response)
        data = response.json()
        
        self._save_to_cache(cache_path, data)
        return data

    def get_sector_performance(self, sector: str) -> Dict:
        """Retrieve sector performance data."""
        cache_key = f"sector_{sector.replace(' ', '_')}"
        cache_path = self._get_cache_path(cache_key)

        if self._is_cache_valid(cache_path):
            cached_data = self._load_from_cache(cache_path)
            if cached_data:
                return cached_data

        url = f"https://www.alphavantage.co/query?function=SECTOR&apikey={self.api_key}"
        response = requests.get(url)
        self._handle_api_error(response)
        data = response.json()

        sector_data = {}
        for performance_type, sectors in data.items():
            sector_value = sectors.get(sector)
            if sector_value is not None:
                sector_data[performance_type] = sector_value

        if not sector_data:
            raise ValueError(f"No data found for sector: {sector}")

        self._save_to_cache(cache_path, sector_data)
        return sector_data

    def get_news_sentiment(
        self,
        focus_areas: List[str],
        time_from: Optional[str] = None,
        time_to: Optional[str] = None,
        sort: str = 'RELEVANCE',
        limit: int = 10
    ) -> Dict:
        """Retrieve news and sentiment data."""
        if not time_from:
            time_from = (datetime.utcnow() - timedelta(days=30)).strftime('%Y%m%dT%H%M')
        if not time_to:
            time_to = datetime.utcnow().strftime('%Y%m%dT%H%M')

        cache_key = f"news_sentiment_" + "_".join([
            ",".join(focus_areas),
            time_from,
            time_to,
            sort,
            str(limit)
        ])
        cache_path = self._get_cache_path(cache_key)

        self.logger.info(f"Retrieving news for focus areas: {focus_areas}")
        self.logger.info(f"Time range: {time_from} to {time_to}")

        # Check cache first
        if self._is_cache_valid(cache_path):
            try:
                cached_data = self._load_from_cache(cache_path)
                if cached_data and 'feed' in cached_data:
                    self.logger.info(f"Retrieved {len(cached_data['feed'])} news items from cache")
                    return cached_data
            except Exception as e:
                self.logger.warning(f"Cache retrieval failed, continuing with fresh data: {str(e)}")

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
        
            for idx, article in enumerate(news_feed[:5], 1):
                self.logger.info(f"\nArticle {idx}:")
                self.logger.info(f"Title: {article.get('title', 'No title')}")
                self.logger.info(f"Time Published: {article.get('time_published', 'No time')}")
                self.logger.info(f"Sentiment: {article.get('overall_sentiment_score', 'N/A')} "
                             f"({article.get('overall_sentiment_label', 'N/A')})")
            
            if len(news_feed) > 5:
                self.logger.info(f"... and {len(news_feed) - 5} more articles")

            # Try to save to cache but don't fail if it doesn't work
            try:
                self._save_to_cache(cache_path, data)
            except Exception as cache_error:
                self.logger.warning(f"Failed to save to cache: {str(cache_error)}")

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
    
    async def get_financial_metrics_async(self, focus_area: str) -> Dict:
        """
        Asynchronous version of get_financial_metrics with improved error handling,
        timeouts, and progress tracking.
        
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
            'cache_hits': 0,
            'errors': []
        }

        try:
            # Step 1: Check cache first
            cache_key = f"financial_metrics_{focus_area}"
            cached_data = await asyncio.to_thread(
                self._load_from_cache,
                self._get_cache_path(cache_key)
            )
            
            if cached_data:
                analysis_context['cache_hits'] += 1
                return cached_data

            # Step 2: Process based on input type with timeout
            async with asyncio.timeout(60):  # 1 minute timeout for processing
                if self.is_ticker(focus_area):
                    result = await self._process_ticker_data_async(
                        focus_area.upper(),
                        analysis_context
                    )
                else:
                    result = await self._process_company_or_sector_data_async(
                        focus_area,
                        analysis_context
                    )

            # Step 3: Cache successful results
            if result and result.get('status') == 'success':
                await asyncio.to_thread(
                    self._save_to_cache,
                    self._get_cache_path(cache_key),
                    result
                )

            return result

        except TimeoutError:
            error_msg = f"Timeout while processing financial data for {focus_area}"
            logger.error(error_msg)
            analysis_context['errors'].append(error_msg)
            return self._create_error_response(error_msg, analysis_context)
        except Exception as e:
            error_msg = f"Error in financial analysis: {str(e)}"
            logger.error(error_msg)
            analysis_context['errors'].append(error_msg)
            return self._create_error_response(str(e), analysis_context)

    async def _process_ticker_data_async(self, ticker: str, context: Dict) -> Dict:
        """Process ticker data asynchronously with retries."""
        retries = 3
        backoff = 1

        for attempt in range(retries):
            try:
                # Step 1: Get company overview
                async with asyncio.timeout(30):
                    company_data = await asyncio.to_thread(
                        self.get_company_overview,
                        ticker
                    )
                    if not company_data or 'Symbol' not in company_data:
                        raise ValueError(f"Invalid company data for ticker: {ticker}")

                # Step 2: Get sector data
                sector = company_data.get('Sector')
                if sector:
                    async with asyncio.timeout(30):
                        sector_data = await asyncio.to_thread(
                            self.get_sector_performance,
                            sector
                        )
                        company_data['sector_performance'] = sector_data

                # Step 3: Get news sentiment
                async with asyncio.timeout(30):
                    news_data = await asyncio.to_thread(
                        self.get_news_sentiment,
                        [ticker]
                    )
                    company_data['news_sentiment'] = news_data

                return {
                    'status': 'success',
                    'focus_area': ticker,
                    'analysis_type': 'company',
                    'data': company_data,
                    'timestamp': context['timestamp'],
                    'retrieval_metrics': {
                        'attempts': attempt + 1,
                        'cache_hits': context['cache_hits']
                    }
                }

            except TimeoutError:
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(backoff)
                backoff *= 2
            except Exception as e:
                if attempt == retries - 1:
                    raise
                logger.warning(f"Ticker processing attempt {attempt + 1} failed: {str(e)}")
                await asyncio.sleep(backoff)
                backoff *= 2

    async def _process_company_or_sector_data_async(self, focus_area: str, context: Dict) -> Dict:
        """Process company or sector data asynchronously with retries."""
        retries = 3
        backoff = 1

        for attempt in range(retries):
            try:
                # Step 1: Try company search
                async with asyncio.timeout(30):
                    symbol = await asyncio.to_thread(
                        self.search_company,
                        focus_area
                    )
                    if symbol:
                        return await self._process_ticker_data_async(symbol, context)

                # Step 2: Try sector analysis
                try:
                    async with asyncio.timeout(30):
                        sector_data = await asyncio.to_thread(
                            self.get_sector_performance,
                            focus_area
                        )
                        return {
                            'status': 'success',
                            'focus_area': focus_area,
                            'analysis_type': 'sector',
                            'data': sector_data,
                            'timestamp': context['timestamp']
                        }
                except ValueError:
                    pass

                # Step 3: Handle as topic with news sentiment
                async with asyncio.timeout(30):
                    news_data = await asyncio.to_thread(
                        self.get_news_sentiment,
                        [focus_area]
                    )
                    return {
                        'status': 'success',
                        'focus_area': focus_area,
                        'analysis_type': 'topic',
                        'data': {'news_sentiment': news_data},
                        'timestamp': context['timestamp']
                    }

            except TimeoutError:
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(backoff)
                backoff *= 2
            except Exception as e:
                if attempt == retries - 1:
                    raise
                logger.warning(f"Processing attempt {attempt + 1} failed: {str(e)}")
                await asyncio.sleep(backoff)
                backoff *= 2

    def get_financial_metrics(self, focus_area: str) -> Dict:
        """
        Synchronous wrapper for get_financial_metrics_async.
        Uses the default event loop to run the async version.
        
        Args:
            focus_area (str): Area to analyze
            
        Returns:
            Dict: Financial analysis results
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        try:
            return loop.run_until_complete(
                self.get_financial_metrics_async(focus_area)
            )
        finally:
            if not loop.is_running():
                loop.close()

    def _create_error_response(self, error_msg: str, context: Dict) -> Dict:
        """Creates standardized error response with context preservation."""
        return {
            'status': 'error',
            'focus_area': context['focus_area'],
            'error': error_msg,
            'timestamp': context['timestamp'],
            'context': {k: v for k, v in context.items() if k not in ('timestamp', 'focus_area')}
        }