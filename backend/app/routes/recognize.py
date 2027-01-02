"""POST /recognize: audio clip in, song out."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app import db
from app.audio import BadClip, fingerprint_audio, read_clip
from app.limits import limit_clips
from engine.audio import OVERLAP, SAMPLE_RATE, WINDOW
from engine.matcher import MIN_VOTES, best_match, find_match

MAX_BYTES = 5 * 1024 * 1024
STEP_SECONDS = (WINDOW - OVERLAP) / SAMPLE_RATE  # one time step, about 46 ms

router = APIRouter()


def points_in_song(fingerprints, index, song_id, difference):
    """Return two lists of [clip second, song second] for the winning song.

    First the matches that voted for the winning position, then the ones that point elsewhere.
    """
    agree, other = [], []
    for hash_value, clip_t in fingerprints:
        for found_id, song_t in index.get(hash_value, []):
            if found_id == song_id:
                point = [round(clip_t * STEP_SECONDS, 2), round(song_t * STEP_SECONDS, 2)]
                (agree if song_t - clip_t == difference else other).append(point)
    return agree, other


# "def", not "async def": FastAPI then runs it in a separate thread,
# so one slow clip doesn't freeze the API for everyone else.
@router.post("/recognize", dependencies=[Depends(limit_clips)])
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
            closest = find_match(fingerprints, index)
            score = closest[0][1] if closest else 0
            return {"song": None, "score": score, "votes_needed": MIN_VOTES}
        (song_id, difference), votes = match
        song = db.get_song(conn, song_id)

    agree, other = points_in_song(fingerprints, index, song_id, difference)
    return {
        "song": song,
        "score": votes,
        "votes_needed": MIN_VOTES,
        "position_seconds": round(difference * STEP_SECONDS, 1),
        "matching_points": agree,
        "other_points": other,
    }
