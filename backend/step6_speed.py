"""Step 6c: measure how long it takes to name a clip.

Usage: python step6_speed.py
"""

import hashlib
import random
import time
from pathlib import Path

import numpy as np

from app import db
from engine.audio import SAMPLE_RATE, load_audio
from engine.matcher import best_match
from step4_match import CLIP_SECONDS, fingerprint_audio

CLIPS = 200
LENGTH = CLIP_SECONDS * SAMPLE_RATE


def main():
    rng = random.Random(6)
    with db.connect() as conn:
        known = db.get_song_ids(conn)
        paths = [*Path("music").glob("*.mp3"), *sorted(Path("music/fma").glob("*.mp3"))]
        paths = [p for p in paths if hashlib.sha256(p.read_bytes()).hexdigest() in known]
        prepare, search = [], []
        for path in rng.choices(paths, k=CLIPS):
            audio = load_audio(path)
            start = rng.randrange(max(1, len(audio) - LENGTH))
            clip = audio[start : start + LENGTH]

            t0 = time.perf_counter()
            fingerprints = fingerprint_audio(clip)
            t1 = time.perf_counter()
            best_match(fingerprints, db.load_index(conn, [h for h, _ in fingerprints]))
            t2 = time.perf_counter()
            prepare.append((t1 - t0) * 1000)
            search.append((t2 - t1) * 1000)
        songs, rows = db.count_rows(conn)

    print(f"{songs} songs, {rows} fingerprints, {CLIPS} clips of {CLIP_SECONDS} seconds")
    for name, times in [
        ("Clip to fingerprints", prepare),
        ("Lookup and voting", search),
        ("Both together", np.add(prepare, search)),
    ]:
        middle, slow = np.percentile(times, [50, 95])
        print(f"{name:21} middle {middle:6.1f} ms   95th percentile {slow:6.1f} ms")


if __name__ == "__main__":
    main()
