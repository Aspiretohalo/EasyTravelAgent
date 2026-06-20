"""Checkpointer factory for agent state persistence."""

from langgraph.checkpoint.memory import MemorySaver
from app.config import settings
import logging

logger = logging.getLogger("easytravel.checkpointer")


def create_checkpointer():
    """Create a checkpointer for agent state persistence.

    Uses RedisSaver if a REDIS_URL is configured, falling back to
    in-memory MemorySaver suitable for development.
    """
    redis_url = settings.REDIS_URL

    if redis_url:
        try:
            from langgraph.checkpoint.redis import RedisSaver
            import redis
            client = redis.from_url(redis_url)
            return RedisSaver(client)
        except ImportError:
            pass

    return MemorySaver()
