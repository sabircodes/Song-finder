"""Add songs (admin only), list them, and check on a job."""

import hashlib
import secrets
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Header, HTTPException, UploadFile

from app import db
from app.config import ADMIN_KEY, UPLOAD_FOLDER
from app.queue import add_song_job, get_job

MAX_SONG_BYTES = 50 * 1024 * 1024

router = APIRouter()
Text = Annotated[str, Form(min_length=1, max_length=300)]


def require_admin(x_admin_key: Annotated[str, Header()] = ""):
    # compare_digest takes the same time for any wrong key, so timing gives nothing away
    if not ADMIN_KEY or not secrets.compare_digest(x_admin_key.encode(), ADMIN_KEY.encode()):
        raise HTTPException(401, "A valid admin key is required.")


@router.post("/songs", status_code=202, dependencies=[Depends(require_admin)])
def add_song(
    file: UploadFile,
    title: Text,
    artist: Text,
    license: Text,
    source_url: Annotated[str | None, Form(max_length=500, pattern="^https?://")] = None,
):
    """Save the file, put a job in the queue and reply without waiting for the worker."""
    data = file.file.read(MAX_SONG_BYTES + 1)
    if len(data) > MAX_SONG_BYTES:
        raise HTTPException(413, "Songs can be at most 50 MB.")
    checksum = hashlib.sha256(data).hexdigest()

    with db.connect() as conn:
        song_id, status = db.add_pending_song(conn, title, artist, license, checksum, source_url)
    if status == "ready":  # this exact file was added before
        return {"song_id": song_id, "status": "ready", "job_id": None}

    # our own file name, never the one the user sent: that could point outside the folder
    path = Path(UPLOAD_FOLDER, checksum)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"song_id": song_id, "status": "pending", "job_id": add_song_job(song_id, path)}


@router.get("/songs")
def list_songs():
    with db.connect() as conn:
        return db.list_songs(conn)


@router.get("/jobs/{job_id}")
def job_status(job_id: str):
    """job = what the queue is doing. song = pending, ready or failed."""
    job = get_job(job_id)
    if job is None:
        raise HTTPException(404, "No such job.")
    song_id = job.args[0]
    with db.connect() as conn:
        return {"job": job.get_status(), "song_id": song_id, "song": db.get_status(conn, song_id)}
