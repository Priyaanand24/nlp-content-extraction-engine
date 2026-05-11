from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
from typing import Optional
from datetime import datetime

from config import get_settings
from pipeline.extractor import ContentExtractor
from pipeline.transformer import ContentTransformer
from services.cache_service import CacheService
from services.error_handler import ErrorHandler
from models.schemas import (
    ExtractionRequest,
    ExtractionResponse,
    SummaryFormat,
    SentimentAnalysis,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="NLP Content Extraction & Transformation Engine",
    description="Extract, analyze, and summarize web content using advanced NLP",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
settings = get_settings()
cache_service = CacheService(settings)
extractor = ContentExtractor(settings)
transformer = ContentTransformer(settings)
error_handler = ErrorHandler()


@app.on_event("startup")
async def startup_event():
    """Initialize services on app startup"""
    logger.info("Starting NLP Content Extraction Engine...")
    await cache_service.connect()
    logger.info("Cache service connected")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on app shutdown"""
    logger.info("Shutting down NLP Content Extraction Engine...")
    await cache_service.disconnect()
    logger.info("Cache service disconnected")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "NLP Content Extraction Engine"
    }


@app.post("/extract", response_model=ExtractionResponse)
async def extract_and_analyze(
    request: ExtractionRequest,
    cache_service: CacheService = Depends(lambda: cache_service)
):
    """
    Extract, summarize, and analyze content from a public URL.
    
    Query Parameters:
    - url: The public URL to extract content from
    - summary_format: "executive" or "simplified" (default: "executive")
    - include_sentiment: Include sentiment/vibe analysis (default: true)
    """
    try:
        # Validate URL
        if not request.url:
            raise ValueError("URL cannot be empty")
        
        # Check cache
        cache_key = f"extraction:{request.url}:{request.summary_format}"
        cached_result = await cache_service.get(cache_key)
        
        if cached_result:
            logger.info(f"Cache hit for URL: {request.url}")
            return ExtractionResponse(**cached_result)
        
        logger.info(f"Processing URL: {request.url}")
        
        # Extract content
        extracted_content = await extractor.extract(request.url)
        
        if not extracted_content:
            raise ValueError("No content extracted from URL")
        
        # Transform content
        summary = await transformer.summarize(
            content=extracted_content,
            format=request.summary_format
        )
        
        # Sentiment analysis
        sentiment = None
        if request.include_sentiment:
            sentiment = await transformer.analyze_sentiment(extracted_content)
        
        # Prepare response
        response = ExtractionResponse(
            url=request.url,
            title=extracted_content.get("title", "Unknown"),
            summary=summary,
            sentiment=sentiment,
            extracted_at=datetime.utcnow(),
            content_length=len(extracted_content.get("text", ""))
        )
        
        # Cache result
        await cache_service.set(
            cache_key,
            response.dict(),
            ttl=settings.cache_ttl
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error processing URL {request.url}: {str(e)}")
        error_response = error_handler.handle_error(e, request.url)
        raise HTTPException(
            status_code=error_response["status_code"],
            detail=error_response["message"]
        )


@app.get("/cache/clear")
async def clear_cache(
    cache_service: CacheService = Depends(lambda: cache_service)
):
    """
    Clear all cached entries (admin endpoint).
    """
    try:
        await cache_service.clear_all()
        logger.info("Cache cleared")
        return {"status": "success", "message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear cache")


@app.get("/cache/stats")
async def cache_stats(
    cache_service: CacheService = Depends(lambda: cache_service)
):
    """
    Get cache statistics.
    """
    try:
        stats = await cache_service.get_stats()
        return stats
    except Exception as e:
        logger.error(f"Error fetching cache stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch cache stats")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.fast_api_host,
        port=settings.fast_api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
