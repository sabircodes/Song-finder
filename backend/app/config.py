import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://song:song@127.0.0.1:5433/song")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
