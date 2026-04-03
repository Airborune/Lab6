import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel, Field
from redis.asyncio import Redis

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_CHANNEL = os.getenv("REDIS_CHANNEL", "orders.events")

app = FastAPI(title="Order Service (Publisher)")

redis: Redis | None = None


class CreateOrderRequest(BaseModel):
    customer_email: str = Field(..., examples=["user@example.com"])
    amount: float = Field(..., gt=0, examples=[1999.99])


@app.on_event("startup")
async def startup():
    global redis
    redis = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


@app.on_event("shutdown")
async def shutdown():
    global redis
    if redis is not None:
        await redis.close()
        redis = None

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/orders")
async def create_order(body: CreateOrderRequest):
    order_id = str(uuid.uuid4())
    event = {
        "event_type": "OrderCreated",
        "event_version": 1,
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "data": {
            "order_id": order_id,
            "customer_email": body.customer_email,
            "amount": body.amount,
        },
    }

    assert redis is not None, "Redis client is not initialized"
    await redis.publish(REDIS_CHANNEL, json.dumps(event, ensure_ascii=False))

    return {"status": "published", "channel": REDIS_CHANNEL, "order_id": order_id}
