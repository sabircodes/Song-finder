import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://song:song@127.0.0.1:5433/song")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
ADMIN_KEY = os.getenv("ADMIN_KEY", "")  # empty means nobody can add songs
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
CLIPS_PER_MINUTE = int(os.getenv("CLIPS_PER_MINUTE", "10"))  # for each IP address
