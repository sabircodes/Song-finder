"""The connection to Redis and the queue of songs waiting to be processed."""

from redis import Redis
from rq import Callback, Queue, Retry

from app.config import REDIS_URL

redis = Redis.from_url(REDIS_URL, socket_connect_timeout=2)
songs_queue = Queue("songs", connection=redis)

ONE_DAY = 24 * 60 * 60


def add_song_job(song_id, path):
    """Ask the worker to process a song. Returns the job's ID straight away."""
    job = songs_queue.enqueue(
        "app.tasks.process_song",  # named as text, so the API never has to import the worker's code
        song_id,
        str(path),
        retry=Retry(max=3),  # try again if the worker crashes
        on_failure=Callback("app.tasks.give_up"),
        job_timeout=300,
        result_ttl=ONE_DAY,  # how long GET /jobs/{id} can still find a finished job
    )
    return job.id


def get_job(job_id):
    return songs_queue.fetch_job(job_id)
