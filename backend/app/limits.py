"""Limit how many clips one person can send. Redis does the counting."""

import time

from fastapi import HTTPException, Request
from redis import RedisError

from app.config import CLIPS_PER_MINUTE
from app.queue import redis


def limit_clips(request: Request):
    now = int(time.time())
    # A new name every minute, so each minute starts counting from zero
    name = f"clips:{request.client.host}:{now // 60}"
    try:
        with redis.pipeline() as both:  # sent together, so a counter never stays without an end time
            both.incr(name)
            both.expire(name, 60)
            count, _ = both.execute()
    except RedisError:
        return  # counting is broken, but finding songs still works, so let people in
    if count > CLIPS_PER_MINUTE:
        wait = 60 - now % 60
        raise HTTPException(
            429, f"Too many clips. Try again in {wait} seconds.", {"Retry-After": str(wait)}
        )
