import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Handle and translate errors to user-friendly responses"""
    
    def __init__(self):
        self.error_map = {
            "Invalid URL": (400, "Invalid URL format. Please provide a valid HTTP(S) URL."),
            "Timeout": (504, "Request timeout. The URL took too long to respond."),
            "HTTP 404": (404, "URL not found or no longer accessible."),
            "HTTP 403": (403, "Access denied to this URL (possibly paywalled)."),
            "No content": (422, "No extractable content found at this URL."),
            "Connection error": (503, "Failed to connect to the URL."),
            "Paywalled": (422, "This content appears to be behind a paywall."),
        }
    
    def handle_error(self, exception: Exception, url: str = "") -> Dict[str, Any]:
        """
        Handle exception and return user-friendly error response.
        
        Args:
            exception: The exception that occurred
            url: The URL being processed (for logging)
            
        Returns:
            Dictionary with status_code and message
        """
        error_str = str(exception)
        
        logger.error(f"Error processing {url}: {error_str}")
        
        # Check for known error patterns
        for error_key, (status_code, message) in self.error_map.items():
            if error_key.lower() in error_str.lower():
                return {
                    "status_code": status_code,
                    "message": message,
                    "error_type": error_key
                }
        
        # Handle ValueError
        if isinstance(exception, ValueError):
            return {
                "status_code": 400,
                "message": f"Invalid input: {error_str}",
                "error_type": "ValueError"
            }
        
        # Handle TimeoutError
        if isinstance(exception, TimeoutError):
            return {
                "status_code": 504,
                "message": "Request timeout. Please try again.",
                "error_type": "TimeoutError"
            }
        
        # Default error response
        return {
            "status_code": 500,
            "message": "An unexpected error occurred. Please try again later.",
            "error_type": type(exception).__name__
        }
