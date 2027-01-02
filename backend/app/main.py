"""API entry point: starts the app and connects the routes."""

import psycopg
from fastapi import FastAPI
from redis import Redis
from rq import Worker

from app.config import DATABASE_URL, REDIS_URL
from app.routes import recognize, songs

app = FastAPI(title="Song Finder")
app.include_router(recognize.router)
app.include_router(songs.router)


def database_ok():
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=2) as conn:
            conn.execute("SELECT count(*) FROM songs")
        return True
    except psycopg.Error:
        return False


def redis_and_worker_ok():
    try:
        redis = Redis.from_url(REDIS_URL, socket_connect_timeout=2)
        redis.ping()
        return True, Worker.count(connection=redis) > 0
    except Exception:
        return False, False


@app.get("/health")
def health():
    redis_ok, worker_ok = redis_and_worker_ok()
    return {"database": database_ok(), "redis": redis_ok, "worker": worker_ok}
