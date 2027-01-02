"""The job the worker runs: turn an uploaded song into fingerprints and save them."""

from pathlib import Path

from app import db
from app.audio import fingerprint_audio
from engine.audio import load_audio


def process_song(song_id, path):
    path = Path(path)
    with db.connect() as conn:
        # After a crash the same job runs again, so first check if there is still work to do
        if db.get_status(conn, song_id) == "pending":
            try:
                fingerprints = fingerprint_audio(load_audio(path))
            except (RuntimeError, ValueError):  # not audio, or too short: trying again won't help
                fingerprints = []
            if fingerprints:
                db.save_fingerprints(conn, song_id, fingerprints)
            else:
                db.mark_failed(conn, song_id)
    path.unlink(missing_ok=True)  # the upload is only deleted once the result is saved


def give_up(job, connection, *error):
    """Runs after every failed try. Mark the song as failed only when no tries are left."""
    if not job.retries_left:
        song_id, path = job.args
        with db.connect() as conn:
            db.mark_failed(conn, song_id)
        Path(path).unlink(missing_ok=True)
