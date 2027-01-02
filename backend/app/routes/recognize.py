"""POST /recognize: audio clip in, song out."""

from fastapi import APIRouter, HTTPException, UploadFile

from app import db
from app.audio import BadClip, fingerprint_audio, read_clip
from engine.audio import OVERLAP, SAMPLE_RATE, WINDOW
from engine.matcher import best_match

MAX_BYTES = 5 * 1024 * 1024
STEP_SECONDS = (WINDOW - OVERLAP) / SAMPLE_RATE  # one time step, about 46 ms

router = APIRouter()


def matching_points(fingerprints, index, song_id, difference):
    """Return [clip second, song second] for every fingerprint that voted for the winner."""
    return [
        [round(clip_t * STEP_SECONDS, 2), round(song_t * STEP_SECONDS, 2)]
        for hash_value, clip_t in fingerprints
        for found_id, song_t in index.get(hash_value, [])
        if found_id == song_id and song_t - clip_t == difference
    ]


# "def", not "async def": FastAPI then runs it in a separate thread,
# so one slow clip doesn't freeze the API for everyone else.
@router.post("/recognize")
def recognize(clip: UploadFile):
    data = clip.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Clips can be at most 5 MB.")
    try:
        fingerprints = fingerprint_audio(read_clip(data))
    except BadClip as error:
        raise HTTPException(400, str(error))

    with db.connect() as conn:
        index = db.load_index(conn, [hash_value for hash_value, _ in fingerprints])
        match = best_match(fingerprints, index)
        if match is None:
            return {"song": None}
        (song_id, difference), votes = match
        song = db.get_song(conn, song_id)

    return {
        "song": song,
        "score": votes,
        "position_seconds": round(difference * STEP_SECONDS, 1),
        "matching_points": matching_points(fingerprints, index, song_id, difference),
    }
