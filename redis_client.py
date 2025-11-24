import os
import redis.asyncio as redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

client: redis.Redis = redis.from_url(REDIS_URL, decode_responses=True)

async def get_balance(motorista: str) -> float:
    key = f"saldo:{motorista.lower()}"
    val = await client.get(key)
    return float(val) if val is not None else 0.0

async def add_balance_atomic(motorista: str, amount: float):
    key = f"saldo:{motorista.lower()}"
    # Using WATCH/MULTI/EXEC for atomic update
    while True:
        try:
            async with client.pipeline() as pipe:
                await pipe.watch(key)
                cur = await client.get(key)
                cur_f = float(cur) if cur is not None else 0.0
                new = cur_f + float(amount)
                pipe.multi()
                pipe.set(key, repr(new))
                await pipe.execute()
                break
        except redis.exceptions.WatchError:
            continue
