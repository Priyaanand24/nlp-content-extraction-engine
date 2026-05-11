import redis.asyncio as redis
import json
import logging
from typing import Optional, Any, Dict

from config import Settings

logger = logging.getLogger(__name__)


class CacheService:
    """Redis-based caching service"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.redis: Optional[redis.Redis] = None
    
    async def connect(self):
        """
        Connect to Redis.
        """
        try:
            self.redis = await redis.Redis(
                host=self.settings.redis_host,
                port=self.settings.redis_port,
                db=self.settings.redis_db,
                password=self.settings.redis_password,
                decode_responses=True
            )
            # Test connection
            await self.redis.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            self.redis = None
    
    async def disconnect(self):
        """
        Disconnect from Redis.
        """
        if self.redis:
            await self.redis.close()
            logger.info("Disconnected from Redis")
    
    async def get(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None
        """
        try:
            if not self.redis:
                return None
            
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {str(e)}")
            return None
    
    async def set(self, key: str, value: Dict[str, Any], ttl: int = 3600):
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
        """
        try:
            if not self.redis:
                return
            
            json_value = json.dumps(value)
            await self.redis.setex(key, ttl, json_value)
            logger.debug(f"Cached key {key} with TTL {ttl}s")
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {str(e)}")
    
    async def delete(self, key: str):
        """
        Delete value from cache.
        
        Args:
            key: Cache key
        """
        try:
            if not self.redis:
                return
            
            await self.redis.delete(key)
            logger.debug(f"Deleted cache key {key}")
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {str(e)}")
    
    async def clear_all(self):
        """
        Clear all cache entries.
        """
        try:
            if not self.redis:
                return
            
            await self.redis.flushdb()
            logger.info("Cleared all cache entries")
        except Exception as e:
            logger.error(f"Error clearing cache: {str(e)}")
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        try:
            if not self.redis:
                return {"status": "disconnected"}
            
            info = await self.redis.info()
            keys_count = await self.redis.dbsize()
            
            return {
                "status": "connected",
                "keys_count": keys_count,
                "memory_used": info.get('used_memory_human', 'unknown'),
                "redis_version": info.get('redis_version', 'unknown')
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {str(e)}")
            return {"status": "error", "message": str(e)}
