import re
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)


class URLValidator:
    """Validate and sanitize URLs"""
    
    VALID_SCHEMES = ['http', 'https']
    
    def is_valid(self, url: str) -> bool:
        """
        Validate URL format and scheme.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            if not url or not isinstance(url, str):
                return False
            
            # Basic URL pattern
            url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
            if not re.match(url_pattern, url, re.IGNORECASE):
                return False
            
            # Parse and check scheme
            parsed = urlparse(url)
            if parsed.scheme not in self.VALID_SCHEMES:
                return False
            
            if not parsed.netloc:
                return False
            
            return True
        except Exception as e:
            logger.error(f"Error validating URL {url}: {str(e)}")
            return False
    
    def sanitize(self, url: str) -> str:
        """
        Sanitize URL by removing fragments and normalizing.
        
        Args:
            url: URL to sanitize
            
        Returns:
            Sanitized URL
        """
        try:
            parsed = urlparse(url)
            # Remove fragment
            sanitized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if parsed.query:
                sanitized += f"?{parsed.query}"
            return sanitized
        except Exception as e:
            logger.error(f"Error sanitizing URL: {str(e)}")
            return url
