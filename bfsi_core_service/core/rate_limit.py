# core/rate_limit.py

import time
from redis.asyncio import Redis
from config.settings import settings

# Initialize the global async Redis client
redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)


async def is_rate_limited(identifier: str, limit: int, window_seconds: int) -> bool:
    """
    Sliding window rate limit using Redis Sorted Sets.
    Executes atomically via a pipeline to minimize network latency (KISS).

    Returns True if the limit is breached, False otherwise.
    """
    current_time = time.time()
    window_start = current_time - window_seconds
    redis_key = f"rate_limit:{identifier}"

    async with redis_client.pipeline(transaction=True) as pipe:
        # 1. Clear timestamps older than the sliding window
        pipe.zremrangebyscore(redis_key, 0, window_start)
        # 2. Count the remaining valid timestamps in the current window
        pipe.zcard(redis_key)
        # 3. Add the new request timestamp
        pipe.zadd(redis_key, {str(current_time): current_time})
        # 4. Refresh TTL to prevent memory leaks for dormant keys
        pipe.expire(redis_key, window_seconds)

        # Execute the transaction
        results = await pipe.execute()

    # results[1] maps to the zcard (count) command executed BEFORE the new record was added
    request_count = results[1]

    return request_count >= limit