"""Step 5a: save every song in the music folder to PostgreSQL.

Usage: python step5_load.py    (Docker must be running)
"""

import hashlib
import sys
from pathlib import Path

from app import db
from engine.audio import load_audio
from step4_match import fingerprint_audio


def main():
    paths = sorted(Path("music").glob("*.mp3"))
    if not paths:
        sys.exit("Put some .mp3 files in the music folder first.")

    with db.connect() as conn:
        for path in paths:
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            fingerprints = fingerprint_audio(load_audio(path))
            db.save_song(conn, path.stem, "unknown", "local testing only", checksum, fingerprints)
            print(f"Saved {path.stem}: {len(fingerprints)} fingerprints")
        db.update_statistics(conn)
        songs, fingerprints = db.count_rows(conn)
        print(f"Database now has {songs} songs and {fingerprints} fingerprints")


if __name__ == "__main__":
    main()
