import logging
from typing import Optional, List
import openai
from textblob import TextBlob

from config import Settings
from models.schemas import Summary, SentimentAnalysis

logger = logging.getLogger(__name__)


class ContentTransformer:
    """Transform content using NLP and LLM"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        openai.api_key = settings.openai_api_key
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
    
    async def summarize(self, content: dict, format: str = "executive") -> Summary:
        """
        Generate a three-point summary of content.
        
        Args:
            content: Dictionary with extracted content
            format: "executive" or "simplified"
            
        Returns:
            Summary object with three key points
        """
        try:
            text = content.get('text', '')
            
            if not text:
                raise ValueError("No text to summarize")
            
            # Truncate text if too long
            truncated_text = text[:3000]
            
            # Choose prompt based on format
            if format == "executive":
                prompt = self._build_executive_prompt(truncated_text)
            else:
                prompt = self._build_simplified_prompt(truncated_text)
            
            # Call OpenAI API
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert content summarizer. Provide concise, clear summaries."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            summary_text = response.choices[0].message.content.strip()
            
            # Parse summary into three points
            summary = self._parse_summary(summary_text)
            
            logger.info(f"Generated {format} summary")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            # Return fallback summary
            return self._generate_fallback_summary(content)
    
    async def analyze_sentiment(self, content: dict) -> SentimentAnalysis:
        """
        Analyze sentiment/vibe of content.
        
        Args:
            content: Dictionary with extracted content
            
        Returns:
            SentimentAnalysis object
        """
        try:
            text = content.get('text', '')
            
            if not text:
                raise ValueError("No text to analyze")
            
            # Use TextBlob for basic sentiment
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 to 1
            
            # Classify vibe
            if polarity > 0.1:
                vibe = "positive"
            elif polarity < -0.1:
                vibe = "negative"
            else:
                vibe = "neutral"
            
            # Get detailed sentiment from LLM
            detailed_sentiment = await self._get_detailed_sentiment(text)
            
            return SentimentAnalysis(
                vibe=detailed_sentiment['vibe'],
                sentiment_score=polarity,
                key_emotions=detailed_sentiment['emotions'],
                confidence=detailed_sentiment['confidence']
            )
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {str(e)}")
            return self._generate_fallback_sentiment()
    
    async def _get_detailed_sentiment(self, text: str) -> dict:
        """
        Get detailed sentiment analysis from LLM.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment details
        """
        try:
            prompt = f"""Analyze the sentiment and emotions in this text. Respond in JSON format:
{{
    "vibe": "positive|negative|neutral|mixed",
    "confidence": 0.0-1.0,
    "emotions": ["emotion1", "emotion2", "emotion3"]
}}

Text: {text[:1000]}"""
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at sentiment analysis. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.5
            )
            
            import json
            sentiment_data = json.loads(response.choices[0].message.content)
            return sentiment_data
            
        except Exception as e:
            logger.error(f"Error getting detailed sentiment: {str(e)}")
            return {
                "vibe": "neutral",
                "confidence": 0.5,
                "emotions": ["uncertain"]
            }
    
    def _build_executive_prompt(self, text: str) -> str:
        """Build prompt for executive summary"""
        return f"""Create a 3-point executive summary of this content. Each point should be:
- 1-2 sentences
- Professional and concise
- Focused on key insights and business impact

Format your response as:
Point 1: [summary]
Point 2: [summary]
Point 3: [summary]

Content:
{text}"""
    
    def _build_simplified_prompt(self, text: str) -> str:
        """Build prompt for simplified summary"""
        return f"""Create a 3-point simplified summary of this content. Each point should be:
- 1-2 sentences
- Easy to understand (8th-grade reading level)
- Accessible to a general audience

Format your response as:
Point 1: [summary]
Point 2: [summary]
Point 3: [summary]

Content:
{text}"""
    
    def _parse_summary(self, summary_text: str) -> Summary:
        """
        Parse LLM response into Summary object.
        
        Args:
            summary_text: Raw summary text from LLM
            
        Returns:
            Summary object
        """
        lines = summary_text.split('\n')
        points = []
        
        for line in lines:
            if line.strip().startswith('Point'):
                # Extract content after "Point X: "
                content = line.split(':', 1)
                if len(content) > 1:
                    points.append(content[1].strip())
        
        # Ensure we have 3 points
        while len(points) < 3:
            points.append("Content point unavailable")
        
        return Summary(
            point_1=points[0][:500],
            point_2=points[1][:500],
            point_3=points[2][:500]
        )
    
    def _generate_fallback_summary(self, content: dict) -> Summary:
        """
        Generate fallback summary using text analysis.
        
        Args:
            content: Dictionary with extracted content
            
        Returns:
            Summary object
        """
        text = content.get('text', '')[:500]
        sentences = text.split('.')
        
        return Summary(
            point_1=sentences[0] if len(sentences) > 0 else "Content analysis in progress",
            point_2=sentences[1] if len(sentences) > 1 else "Content analysis in progress",
            point_3=sentences[2] if len(sentences) > 2 else "Content analysis in progress"
        )
    
    def _generate_fallback_sentiment(self) -> SentimentAnalysis:
        """
        Generate fallback sentiment analysis.
        
        Returns:
            SentimentAnalysis object
        """
        return SentimentAnalysis(
            vibe="neutral",
            sentiment_score=0.0,
            key_emotions=["uncertain"],
            confidence=0.5
        )
