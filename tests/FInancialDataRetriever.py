"""
Financial Data Retriever Test Utility

This script provides a user-friendly interface for testing the FinancialDataRetriever class
from the project. It allows users to experiment with all major functionalities of the
retriever including company lookups, financial metrics retrieval, sector performance,
and news sentiment analysis.

Key capabilities demonstrated:
- Retrieving company data by ticker or company name search
- Getting sector performance metrics
- Fetching news and sentiment data for specific focus areas
- Retrieving comprehensive financial metrics with rich contextual information

Usage:
    python financial_retriever_test.py

Environment Variables:
    FINANCIAL_API_KEY - Your Alpha Vantage API key (required)
"""

import os
import json
import sys
from datetime import datetime, timedelta
import logging
from dotenv import load_dotenv
import unittest

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("financial_test")

# Load environment variables from .env file if present
load_dotenv()

# Try to import the FinancialDataRetriever from the project
try:
    from financial_data_retriever import FinancialDataRetriever
except ImportError:
    # If not found, define a minimal version for standalone testing
    logger.warning("Could not import FinancialDataRetriever from project modules.")
    logger.warning("Using a minimal implementation for standalone testing.")
    
    # Import necessary modules
    import requests
    import json
    import hashlib
    from datetime import datetime, timedelta
    from typing import Dict, List, Any, Optional, Union, Tuple
    
    class FinancialDataRetriever:
        """Retrieves financial data based on focus areas like sectors, industries, company names, or ticker symbols."""
        def __init__(self, api_key: str):
            self.api_key = api_key
            self.cache_dir = 'storage/financial_cache'
            self.logger = logging.getLogger(__name__)
            self.cache_duration = timedelta(hours=12)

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
            
            if response.status_code != 200:
                self.logger.error(f"API request failed with status code {response.status_code}")
                return None
                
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
            
            if response.status_code != 200:
                self.logger.error(f"API request failed with status code {response.status_code}")
                return {}
                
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
            
            if response.status_code != 200:
                self.logger.error(f"API request failed with status code {response.status_code}")
                return {}
                
            data = response.json()

            sector_data = {}
            for performance_type, sectors in data.items():
                sector_value = sectors.get(sector)
                if sector_value is not None:
                    sector_data[performance_type] = sector_value

            if not sector_data:
                self.logger.warning(f"No data found for sector: {sector}")
                return {}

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
                time_from = (datetime.now() - timedelta(days=30)).strftime('%Y%m%dT%H%M')
            if not time_to:
                time_to = datetime.now().strftime('%Y%m%dT%H%M')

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

        def get_financial_metrics(self, focus_area: str) -> Dict:
            """
            Get comprehensive financial metrics for a focus area (ticker, company, sector, or topic).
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
                    # Get company overview with cache awareness
                    company_data = self.get_company_overview(focus_area.upper())
                    if not company_data or 'Symbol' not in company_data:
                        return {
                            'status': 'error',
                            'focus_area': focus_area,
                            'error': f"Invalid company data for ticker: {focus_area}",
                            'timestamp': analysis_context['timestamp']
                        }

                    # Enrich with sector data
                    enriched_data = {'company': company_data}
                    analysis_context['retrieval_attempts'] += 1

                    # Add sector context if available
                    sector = company_data.get('Sector')
                    if sector:
                        try:
                            sector_data = self.get_sector_performance(sector)
                            enriched_data['sector'] = sector_data
                            analysis_context['retrieval_attempts'] += 1
                        except Exception as e:
                            self.logger.warning(f"Could not get sector data for {sector}: {str(e)}")
                            enriched_data['sector'] = {'error': str(e)}

                    # Add news sentiment
                    try:
                        time_from = (datetime.now() - timedelta(days=30)).strftime('%Y%m%dT%H%M')
                        time_to = datetime.now().strftime('%Y%m%dT%H%M')
                    
                        news_data = self.get_news_sentiment(
                            focus_areas=[focus_area],
                            time_from=time_from,
                            time_to=time_to,
                            sort='RELEVANCE',
                            limit=5
                        )
                    
                        if news_data and 'feed' in news_data:
                            enriched_data['news'] = {
                                'articles': news_data['feed'],
                                'timestamp': datetime.now().isoformat(),
                                'source_count': len(news_data['feed'])
                            }
                        analysis_context['retrieval_attempts'] += 1
                    
                    except Exception as e:
                        self.logger.warning(f"News retrieval error: {str(e)}")
                        enriched_data['news'] = {'error': str(e)}

                    return {
                        'status': 'success',
                        'focus_area': focus_area,
                        'analysis_type': 'company',
                        'financial_data': enriched_data['company'],
                        'supplementary_data': enriched_data.get('sector', {}),
                        'news_context': enriched_data.get('news', {}),
                        'timestamp': analysis_context['timestamp'],
                        'retrieval_metrics': {
                            'attempts': analysis_context['retrieval_attempts'],
                            'cache_hits': analysis_context['cache_hits']
                        }
                    }

                # Step 2: Company Search with Fallback Chain
                # Try company search first
                symbol = self.search_company(focus_area)
                if symbol:
                    analysis_context['retrieval_attempts'] += 1
                    # Recursively call with the found ticker symbol
                    return self.get_financial_metrics(symbol)

                # Try sector analysis
                try:
                    sector_data = self.get_sector_performance(focus_area)
                    if sector_data:
                        analysis_context['retrieval_attempts'] += 1
                        
                        # Add news context
                        news_data = self.get_news_sentiment(
                            focus_areas=[focus_area],
                            sort='RELEVANCE',
                            limit=5
                        )
                        
                        news_context = {}
                        if news_data and 'feed' in news_data:
                            news_context = {
                                'articles': news_data['feed'],
                                'timestamp': datetime.now().isoformat(),
                                'source_count': len(news_data['feed'])
                            }
                            
                        return {
                            'status': 'success',
                            'focus_area': focus_area,
                            'analysis_type': 'sector',
                            'financial_data': sector_data,
                            'news_context': news_context,
                            'timestamp': analysis_context['timestamp'],
                            'retrieval_metrics': {
                                'attempts': analysis_context['retrieval_attempts'],
                                'cache_hits': analysis_context['cache_hits']
                            }
                        }
                except:
                    # Fall through to topic handling
                    pass

                # Handle as topic
                news_data = self.get_news_sentiment(
                    focus_areas=[focus_area],
                    sort='RELEVANCE',
                    limit=5
                )
                
                news_context = {}
                if news_data and 'feed' in news_data:
                    news_context = {
                        'articles': news_data['feed'],
                        'timestamp': datetime.now().isoformat(),
                        'source_count': len(news_data['feed'])
                    }
            
                return {
                    'status': 'success',
                    'focus_area': focus_area,
                    'analysis_type': 'topic',
                    'news_context': news_context,
                    'timestamp': analysis_context['timestamp'],
                    'retrieval_metrics': {
                        'attempts': analysis_context['retrieval_attempts'],
                        'cache_hits': analysis_context['cache_hits']
                    }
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


def print_banner():
    """Print the application banner."""
    print("\n" + "=" * 80)
    print("  FINANCIAL DATA RETRIEVER - TEST UTILITY")
    print("=" * 80)
    print("This utility allows you to test the FinancialDataRetriever functionality.")
    print("You can query financial data by company name, ticker, sector, or topic.")
    print("-" * 80)


def print_menu():
    """Print the main menu options."""
    print("\nAvailable Options:")
    print("  1. Company Search - Find ticker symbol for a company")
    print("  2. Company Overview - Get detailed company information")
    print("  3. Sector Performance - Get performance metrics for a sector")
    print("  4. News & Sentiment - Get news and sentiment for topics/companies")
    print("  5. Full Financial Metrics - Comprehensive financial analysis")
    print("  0. Exit")
    print("-" * 80)


def format_json(data):
    """Format JSON data for better readability."""
    return json.dumps(data, indent=2)


def handle_company_search(retriever):
    """Handle the company search functionality."""
    print("\n=== COMPANY SEARCH ===")
    print("This function searches for a company's ticker symbol using keywords.")
    
    keywords = input("\nEnter company name or keywords: ").strip()
    if not keywords:
        print("No keywords provided. Returning to main menu.")
        return
        
    print(f"\nSearching for ticker symbol for '{keywords}'...")
    symbol = retriever.search_company(keywords)
    
    if symbol:
        print(f"\nFound ticker symbol: {symbol}")
    else:
        print(f"\nNo ticker symbol found for '{keywords}'.")


def handle_company_overview(retriever):
    """Handle the company overview functionality."""
    print("\n=== COMPANY OVERVIEW ===")
    print("This function retrieves detailed information about a company using its ticker symbol.")
    
    symbol = input("\nEnter ticker symbol (e.g., AAPL, MSFT, GOOGL): ").strip().upper()
    if not symbol:
        print("No symbol provided. Returning to main menu.")
        return
        
    print(f"\nRetrieving overview for '{symbol}'...")
    overview = retriever.get_company_overview(symbol)
    
    if overview and 'Symbol' in overview:
        print(f"\nCompany Overview for {symbol} ({overview.get('Name', 'Unknown')}):")
        print(f"  Sector: {overview.get('Sector', 'N/A')}")
        print(f"  Industry: {overview.get('Industry', 'N/A')}")
        print(f"  Exchange: {overview.get('Exchange', 'N/A')}")
        print(f"  Market Cap: {overview.get('MarketCapitalization', 'N/A')}")
        print(f"  P/E Ratio: {overview.get('PERatio', 'N/A')}")
        print(f"  Beta: {overview.get('Beta', 'N/A')}")
        print(f"  52-Week High: {overview.get('52WeekHigh', 'N/A')}")
        print(f"  52-Week Low: {overview.get('52WeekLow', 'N/A')}")
        
        # Ask if the user wants to see the full JSON data
        if input("\nShow full data? (y/n): ").strip().lower() == 'y':
            print("\nFull Company Overview Data:")
            print(format_json(overview))
    else:
        print(f"\nNo company overview found for '{symbol}'.")


def handle_sector_performance(retriever):
    """Handle the sector performance functionality."""
    print("\n=== SECTOR PERFORMANCE ===")
    print("This function retrieves performance metrics for a specific sector.")
    print("Available sectors include: Technology, Energy, Healthcare, Financials, etc.")
    
    sector = input("\nEnter sector name: ").strip()
    if not sector:
        print("No sector provided. Returning to main menu.")
        return
        
    print(f"\nRetrieving performance data for '{sector}' sector...")
    try:
        sector_data = retriever.get_sector_performance(sector)
        
        if sector_data:
            print(f"\nPerformance Metrics for {sector} Sector:")
            for time_period, performance in sector_data.items():
                print(f"  {time_period}: {performance}")
        else:
            print(f"\nNo performance data found for '{sector}' sector.")
    except ValueError as e:
        print(f"\nError: {str(e)}")


def handle_news_sentiment(retriever):
    """Handle the news sentiment functionality."""
    print("\n=== NEWS & SENTIMENT ===")
    print("This function retrieves news and sentiment data for specified focus areas.")
    print("Focus areas can be companies, tickers, sectors, or topics.")
    
    focus_areas_input = input("\nEnter focus areas (comma-separated): ").strip()
    if not focus_areas_input:
        print("No focus areas provided. Returning to main menu.")
        return
        
    focus_areas = [area.strip() for area in focus_areas_input.split(',') if area.strip()]
    
    limit = input("\nEnter number of news articles to retrieve (default: 5): ").strip()
    limit = int(limit) if limit.isdigit() else 5
    
    print(f"\nRetrieving news and sentiment data for {focus_areas}...")
    news_data = retriever.get_news_sentiment(focus_areas=focus_areas, limit=limit)
    
    if news_data and news_data.get('feed'):
        articles = news_data['feed']
        print(f"\nRetrieved {len(articles)} news articles.")
        
        for i, article in enumerate(articles, 1):
            print(f"\nArticle {i}:")
            print(f"  Title: {article.get('title', 'No title')}")
            print(f"  Time Published: {article.get('time_published', 'No time')}")
            print(f"  Sentiment: {article.get('overall_sentiment_score', 'N/A')} "
                  f"({article.get('overall_sentiment_label', 'N/A')})")
            
            # If this is the first article, show the URL and a snippet of the summary
            if i == 1:
                print(f"  URL: {article.get('url', 'No URL')}")
                summary = article.get('summary', 'No summary')
                print(f"  Summary: {summary[:200]}..." if len(summary) > 200 else f"  Summary: {summary}")
        
        # Ask if the user wants to see the full JSON data for a specific article
        article_num = input("\nShow full data for article # (or press Enter to skip): ").strip()
        if article_num.isdigit() and 1 <= int(article_num) <= len(articles):
            print("\nFull Article Data:")
            print(format_json(articles[int(article_num) - 1]))
    else:
        print("\nNo news articles found.")


def handle_financial_metrics(retriever):
    """Handle the financial metrics functionality."""
    print("\n=== FULL FINANCIAL METRICS ===")
    print("This function retrieves comprehensive financial metrics for a focus area.")
    print("The focus area can be a ticker symbol, company name, sector, or topic.")
    
    focus_area = input("\nEnter focus area: ").strip()
    if not focus_area:
        print("No focus area provided. Returning to main menu.")
        return
        
    print(f"\nRetrieving comprehensive financial metrics for '{focus_area}'...")
    metrics = retriever.get_financial_metrics(focus_area)
    
    if metrics:
        print(f"\nFinancial Analysis for {focus_area}:")
        print(f"  Status: {metrics.get('status', 'N/A')}")
        print(f"  Analysis Type: {metrics.get('analysis_type', 'N/A')}")
        print(f"  Timestamp: {metrics.get('timestamp', 'N/A')}")
        print(f"  Retrieval Metrics:")
        print(f"    Attempts: {metrics.get('retrieval_metrics', {}).get('attempts', 'N/A')}")
        print(f"    Cache Hits: {metrics.get('retrieval_metrics', {}).get('cache_hits', 'N/A')}")
        
        # Show available data sections
        sections = []
        if 'financial_data' in metrics and metrics['financial_data']:
            sections.append('financial_data')
        if 'supplementary_data' in metrics and metrics['supplementary_data']:
            sections.append('supplementary_data')
        if 'news_context' in metrics and metrics['news_context']:
            sections.append('news_context')
            
        if sections:
            print("\nAvailable Data Sections:")
            for i, section in enumerate(sections, 1):
                print(f"  {i}. {section}")
                
            section_num = input("\nShow full data for section # (or press Enter to skip): ").strip()
            if section_num.isdigit() and 1 <= int(section_num) <= len(sections):
                selected_section = sections[int(section_num) - 1]
                print(f"\nFull {selected_section.replace('_', ' ').title()} Data:")
                print(format_json(metrics.get(selected_section, {})))
        else:
            print("\nNo detailed data sections available.")
            
        # Ask if the user wants to see the full JSON data
        if input("\nShow full analysis data? (y/n): ").strip().lower() == 'y':
            print("\nFull Financial Metrics Data:")
            print(format_json(metrics))
    else:
        print(f"\nNo financial metrics found for '{focus_area}'.")


def main():
    """Main function to run the test utility."""
    print_banner()
    
    api_key = os.getenv('FINANCIAL_API_KEY', 'OSHC4FF9403H6FH6')
    
    # Initialize the financial data retriever
    try:
        retriever = FinancialDataRetriever(api_key=api_key)
        print(f"\nFinancial Data Retriever initialized successfully.")
        print(f"Cache directory: {retriever.cache_dir}")
    except Exception as e:
        print(f"Error initializing Financial Data Retriever: {str(e)}")
        return
    
    # Main menu loop
    while True:
        print_menu()
        choice = input("\nEnter your choice (0-5): ").strip()
        
        if choice == '0':
            print("\nExiting Financial Data Retriever Test Utility...")
            break
        elif choice == '1':
            handle_company_search(retriever)
        elif choice == '2':
            handle_company_overview(retriever)
        elif choice == '3':
            handle_sector_performance(retriever)
        elif choice == '4':
            handle_news_sentiment(retriever)
        elif choice == '5':
            handle_financial_metrics(retriever)
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()

class TestFinancialDataRetriever(unittest.TestCase):
    def setUp(self):
        """Set up the test environment"""
        self.api_key = os.getenv('FINANCIAL_API_KEY', 'OSHC4FF9403H6FH6')
        self.retriever = FinancialDataRetriever(self.api_key)
        self.cache_dir = 'storage/financial_cache'