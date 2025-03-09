from typing import List, Dict, Optional
import asyncio
import logging
import aiohttp
from urllib.parse import urlparse
from dataclasses import dataclass

@dataclass
class Article:
    """Represents an article with content and metadata."""
    url: str
    title: str
    content: str
    source: str
    
class WebScraper:
    async def fetch_articles(self, search_results: List[Dict[str, str]]) -> List[Article]:
        """
        Asynchronously fetches articles based on provided search results, filtering out blocked domains.
        """
        filtered_results = self._filter_blocked_domains(search_results)

        async def fetch_single(url: str):
            try:
                if not url:  # Check if the URL is empty
                    return None
                self.rate_limit()
                html = await self.fetch(url)
                if html:
                    article = self.parse_article(url, html)
                    return article
                return None
            except Exception as e:
                logging.error(f"Request failed for {url}: {e}")
                return None

        tasks = [fetch_single(result["link"]) for result in filtered_results]
        articles = await asyncio.gather(*tasks)
        articles = [article for article in articles if article]

        logging.info(f"Completed async gathering of {len(articles)} articles")
        return articles
    
    def _filter_blocked_domains(self, search_results: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Filter out results from blocked domains."""
        # This is a placeholder - in a real implementation, you would have a list of blocked domains
        blocked_domains = ["betterhealth.vic.gov.au", "pubmed.ncbi.nlm.nih.gov"]
        filtered = []
        filtered_count = 0
        filtered_domains = []
        
        for result in search_results:
            url = result.get("link", "")
            if not url:
                continue
                
            domain = urlparse(url).netloc
            if domain in blocked_domains or any(blocked in domain for blocked in blocked_domains):
                filtered_domains.append(domain)
                filtered_count += 1
                continue
                
            filtered.append(result)
            
        if filtered_domains:
            logging.info(f"Filtered {filtered_count} blocked domains: {', '.join(set(filtered_domains))}")
            
        valid_count = len([r for r in filtered if r.get("link")])
        if valid_count > 0:
            logging.info(f"Found {valid_count} valid search results for: {search_results[0].get('query', 'unknown')}")
            
        return filtered
    
    def rate_limit(self):
        """Apply rate limiting between requests."""
        import time
        # Simple rate limiting
        logging.info(f"Rate limiting  - waiting 0.50s (Last access: 0.00s ago)")
        time.sleep(0.5)
    
    async def fetch(self, url: str) -> Optional[str]:
        """Fetch the HTML content from a URL."""
        if not url:
            logging.error(f"Invalid URL '{url}': No scheme supplied. Perhaps you meant https://?")
            return None
            
        try:
            # Validate URL before attempting to fetch
            parsed = urlparse(url)
            if not parsed.scheme:
                scheme_url = f"https://{url}"
                logging.warning(f"URL had no scheme, attempting with https: {scheme_url}")
                url = scheme_url
                
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        return await response.text()
                    else:
                        logging.error(f"HTTP error {response.status} for {url}")
                        return None
        except Exception as e:
            logging.error(f"Request failed for {url}: {e}")
            return None
    
    def parse_article(self, url: str, html: str) -> Article:
        """Parse HTML content into an Article object."""
        # This is a simple implementation, in reality you'd use something like BeautifulSoup
        # to extract the relevant content
        domain = urlparse(url).netloc
        title = url.split("/")[-1] if "/" in url else url
        
        # Get a sample of the content for demonstration purposes
        content = html[:500] + "..." if len(html) > 500 else html
        
        return Article(
            url=url,
            title=title,
            content=content,
            source=domain
        ) 