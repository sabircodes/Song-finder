"""Step 5b: name a clip using the songs saved in PostgreSQL.

Usage: python step5_match.py music/song2.mp3 60            (5 seconds, starting at second 60)
       python step5_match.py music/song2.mp3 60 --explain  (also show how the database searched)
       python step5_match.py recording.wav                 (the whole file)
"""

import sys
import time

from app import db
from engine.audio import OVERLAP, SAMPLE_RATE, WINDOW, load_audio
from engine.matcher import best_match
from step4_match import CLIP_SECONDS, fingerprint_audio


def main():
    args = [a for a in sys.argv[1:] if a != "--explain"]
    if len(args) not in (1, 2):
        sys.exit(__doc__)

    clip = load_audio(args[0])
    if len(args) == 2:
        start = int(float(args[1]) * SAMPLE_RATE)
        clip = clip[start : start + CLIP_SECONDS * SAMPLE_RATE]
    if len(clip) < WINDOW:
        sys.exit("This clip is too short.")
    fingerprints = fingerprint_audio(clip)
    hashes = [hash_value for hash_value, _ in fingerprints]

    with db.connect() as conn:
        began = time.perf_counter()
        match = best_match(fingerprints, db.load_index(conn, hashes))
        took = (time.perf_counter() - began) * 1000

        if match is None:
            print("Answer: no match")
        else:
            (song_id, difference), votes = match
            seconds = difference * (WINDOW - OVERLAP) / SAMPLE_RATE
            print(f"Answer: {db.get_title(conn, song_id)}")
            print(f"{votes} votes, clip starts at {seconds:.1f} seconds")
        print(f"Lookup and voting took {took:.0f} ms")

        if "--explain" in sys.argv:
            print("\n" + db.explain_lookup(conn, hashes))


if __name__ == "__main__":
    main()
