import redis.asyncio as redis

from app.config import settings

# One shared async Redis connection, plus the lock/stop-flag helpers used by the streaming endpoint.

redis_client = redis.from_url(settings.redis_url, decode_responses=True)


def _lock_key(conversation_id: str) -> str:
    return f"chat_lock:{conversation_id}"


def _stop_key(conversation_id: str) -> str:
    return f"stop:{conversation_id}"


async def acquire_lock(conversation_id: str) -> bool:
    # SET NX = only succeeds if the key doesn't already exist -> atomic "is it free, and if so take it."
    return bool(await redis_client.set(_lock_key(conversation_id), "1", nx=True, ex=settings.chat_lock_ttl_seconds))


async def release_lock(conversation_id: str) -> None:
    await redis_client.delete(_lock_key(conversation_id))


async def is_locked(conversation_id: str) -> bool:
    return bool(await redis_client.exists(_lock_key(conversation_id)))


async def request_stop(conversation_id: str) -> None:
    await redis_client.set(_stop_key(conversation_id), "1", ex=settings.chat_lock_ttl_seconds)


async def is_stop_requested(conversation_id: str) -> bool:
    return bool(await redis_client.exists(_stop_key(conversation_id)))


async def clear_stop(conversation_id: str) -> None:
    await redis_client.delete(_stop_key(conversation_id))
