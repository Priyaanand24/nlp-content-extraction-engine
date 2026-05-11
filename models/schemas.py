from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SummaryFormat(str, Enum):
    """Summary format types"""
    EXECUTIVE = "executive"
    SIMPLIFIED = "simplified"


class SentimentAnalysis(BaseModel):
    """Sentiment/Vibe analysis result"""
    vibe: str = Field(..., description="Overall emotional tone (positive, negative, neutral, mixed)")
    sentiment_score: float = Field(..., description="Sentiment score from -1 (negative) to 1 (positive)")
    key_emotions: List[str] = Field(..., description="List of detected emotions")
    confidence: float = Field(..., description="Confidence score of the analysis (0-1)")


class Summary(BaseModel):
    """Three-point summary structure"""
    point_1: str = Field(..., description="First key insight or summary point")
    point_2: str = Field(..., description="Second key insight or summary point")
    point_3: str = Field(..., description="Third key insight or summary point")


class ExtractionRequest(BaseModel):
    """Request model for content extraction"""
    url: str = Field(..., description="Public URL to extract content from")
    summary_format: SummaryFormat = Field(
        default=SummaryFormat.EXECUTIVE,
        description="Format of summary: 'executive' or 'simplified'"
    )
    include_sentiment: bool = Field(
        default=True,
        description="Include sentiment/vibe analysis in response"
    )


class ExtractionResponse(BaseModel):
    """Response model for content extraction"""
    url: str = Field(..., description="The processed URL")
    title: str = Field(..., description="Title of the extracted content")
    summary: Summary = Field(..., description="Three-point summary of content")
    sentiment: Optional[SentimentAnalysis] = Field(
        default=None,
        description="Sentiment/vibe analysis of the content"
    )
    extracted_at: datetime = Field(..., description="Timestamp of extraction")
    content_length: int = Field(..., description="Length of original extracted content")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/article",
                "title": "Sample Article Title",
                "summary": {
                    "point_1": "First key insight",
                    "point_2": "Second key insight",
                    "point_3": "Third key insight"
                },
                "sentiment": {
                    "vibe": "positive",
                    "sentiment_score": 0.75,
                    "key_emotions": ["optimistic", "hopeful"],
                    "confidence": 0.92
                },
                "extracted_at": "2024-01-15T10:30:00",
                "content_length": 5432
            }
        }
