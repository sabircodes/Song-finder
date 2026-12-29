import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://song:song@localhost:5433/song")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
