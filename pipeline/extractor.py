import aiohttp
from bs4 import BeautifulSoup
import logging
from typing import Dict, Optional
from urllib.parse import urljoin
import asyncio

from config import Settings
from utils.validators import URLValidator
from utils.cleaners import ContentCleaner

logger = logging.getLogger(__name__)


class ContentExtractor:
    """Extract and parse content from URLs"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.validator = URLValidator()
        self.cleaner = ContentCleaner()
        self.headers = {"User-Agent": settings.user_agent}
    
    async def extract(self, url: str) -> Optional[Dict[str, str]]:
        """
        Extract content from a URL.
        
        Args:
            url: The URL to extract from
            
        Returns:
            Dictionary with title, text, and metadata
        """
        try:
            # Validate URL
            if not self.validator.is_valid(url):
                logger.error(f"Invalid URL: {url}")
                raise ValueError(f"Invalid URL format: {url}")
            
            # Fetch HTML
            html = await self._fetch_html(url)
            if not html:
                raise ValueError("Failed to fetch HTML content")
            
            # Parse content
            content = self._parse_html(html, url)
            
            if not content:
                raise ValueError("No content could be parsed from the URL")
            
            logger.info(f"Successfully extracted content from {url}")
            return content
            
        except Exception as e:
            logger.error(f"Error extracting from {url}: {str(e)}")
            raise
    
    async def _fetch_html(self, url: str) -> Optional[str]:
        """
        Fetch HTML content from URL.
        
        Args:
            url: The URL to fetch
            
        Returns:
            HTML content or None
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=self.settings.request_timeout)
                ) as response:
                    if response.status == 200:
                        content_length = int(response.headers.get('content-length', 0))
                        if content_length > self.settings.max_content_length:
                            logger.warning(f"Content too large: {content_length} bytes")
                            return None
                        
                        return await response.text()
                    else:
                        logger.error(f"HTTP {response.status} for {url}")
                        raise ValueError(f"HTTP {response.status} error")
        except asyncio.TimeoutError:
            logger.error(f"Timeout fetching {url}")
            raise ValueError("Request timeout")
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            raise
    
    def _parse_html(self, html: str, url: str) -> Optional[Dict[str, str]]:
        """
        Parse HTML and extract relevant content.
        
        Args:
            html: Raw HTML content
            url: Source URL (for relative links)
            
        Returns:
            Dictionary with extracted content
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract title
            title = self._extract_title(soup)
            
            # Extract main content
            text = self._extract_main_content(soup)
            
            # Clean content
            text = self.cleaner.clean_text(text)
            
            if not text or len(text.strip()) < 100:
                logger.warning(f"Insufficient content extracted from {url}")
                return None
            
            # Extract metadata
            description = self._extract_description(soup)
            author = self._extract_author(soup)
            publish_date = self._extract_publish_date(soup)
            
            return {
                "title": title,
                "text": text,
                "description": description,
                "author": author,
                "publish_date": publish_date,
                "url": url
            }
        except Exception as e:
            logger.error(f"Error parsing HTML: {str(e)}")
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract title from HTML"""
        # Try og:title first
        og_title = soup.find('meta', property='og:title')
        if og_title:
            return og_title.get('content', 'Unknown')
        
        # Fall back to title tag
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        # Fall back to h1
        h1 = soup.find('h1')
        if h1:
            return h1.get_text().strip()
        
        return 'Unknown'
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main text content from HTML"""
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Try to find article tag first
        article = soup.find('article')
        if article:
            return article.get_text(separator=' ', strip=True)
        
        # Try main tag
        main = soup.find('main')
        if main:
            return main.get_text(separator=' ', strip=True)
        
        # Try div with class 'content' or 'post'
        for div in soup.find_all('div', class_=lambda x: x and ('content' in x or 'post' in x)):
            return div.get_text(separator=' ', strip=True)
        
        # Fall back to body
        body = soup.find('body')
        if body:
            return body.get_text(separator=' ', strip=True)
        
        return soup.get_text(separator=' ', strip=True)
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description"""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            return meta_desc.get('content', '')
        
        og_desc = soup.find('meta', property='og:description')
        if og_desc:
            return og_desc.get('content', '')
        
        return ''
    
    def _extract_author(self, soup: BeautifulSoup) -> str:
        """Extract author information"""
        author_tag = soup.find('meta', attrs={'name': 'author'})
        if author_tag:
            return author_tag.get('content', 'Unknown')
        
        return 'Unknown'
    
    def _extract_publish_date(self, soup: BeautifulSoup) -> str:
        """Extract publish date"""
        date_tag = soup.find('meta', attrs={'property': 'article:published_time'})
        if date_tag:
            return date_tag.get('content', 'Unknown')
        
        return 'Unknown'
