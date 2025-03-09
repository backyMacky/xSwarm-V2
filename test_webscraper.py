import asyncio
import logging
import sys
from webscraper import WebScraper

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

async def test_web_scraper():
    # Sample search results
    search_results = [
        {
            "link": "https://www.example.com",
            "title": "Example Website",
            "snippet": "This is an example website for testing",
            "query": "example test"
        },
        {
            "link": "https://www.python.org",
            "title": "Python Programming Language",
            "snippet": "Python is a programming language",
            "query": "example test"
        },
        {
            "link": "", # This should be skipped
            "title": "Invalid URL",
            "snippet": "This URL is empty and should be skipped",
            "query": "example test"
        }
    ]
    
    scraper = WebScraper()
    articles = await scraper.fetch_articles(search_results)
    
    print(f"\nSuccessfully fetched {len(articles)} articles:")
    for i, article in enumerate(articles, 1):
        print(f"\n--- Article {i} ---")
        print(f"URL: {article.url}")
        print(f"Title: {article.title}")
        print(f"Source: {article.source}")
        print(f"Content preview: {article.content[:100]}...")

if __name__ == "__main__":
    asyncio.run(test_web_scraper()) 