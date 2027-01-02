"""Step 6b: save songs from music/fma until the database holds a given number of songs.

Usage: python step6_load.py 100
       python step6_load.py 1000
"""

import csv
import hashlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from app import db
from engine.audio import WINDOW, load_audio
from step4_match import fingerprint_audio

WORKERS = 6  # songs turned into fingerprints at the same time


def read_song(path):
    """Return (path, checksum, fingerprints), or None for fingerprints if the file is broken."""
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        audio = load_audio(path)
        return path, checksum, fingerprint_audio(audio) if len(audio) >= WINDOW else None
    except Exception:
        return path, checksum, None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = int(sys.argv[1])

    with open("music/fma_tracks.csv", encoding="utf-8", newline="") as file:
        details = {int(row["track_id"]): row for row in csv.DictReader(file)}

    began = time.perf_counter()
    with db.connect() as conn, ProcessPoolExecutor(WORKERS) as pool:
        known = set(db.get_song_ids(conn))
        conn.commit()
        paths = sorted(Path("music/fma").glob("*.mp3"))
        skipped = []
        # small groups, so we stop soon after reaching the target
        for start in range(0, len(paths), 24):
            if len(known) >= target:
                break
            for path, checksum, fingerprints in pool.map(read_song, paths[start : start + 24]):
                if checksum in known or len(known) >= target:
                    continue
                if not fingerprints:
                    skipped.append(path.name)
                    continue
                row = details.get(int(path.stem), {})
                db.save_song(
                    conn,
                    row.get("track_title") or path.stem,
                    row.get("artist_name") or "unknown",
                    row.get("license_title") or "unknown",
                    checksum,
                    fingerprints,
                    row.get("track_url"),
                )
                known.add(checksum)
        db.update_statistics(conn)
        conn.commit()

        songs, fingerprints = db.count_rows(conn)
        table, indexes = db.size_mb(conn)
    print(f"Database: {songs} songs, {fingerprints} fingerprints")
    print(f"Size: {table:.0f} MB of data, {indexes:.0f} MB of indexes")
    print(f"Skipped broken or silent files: {skipped or 'none'}")
    print(f"Took {time.perf_counter() - began:.0f} seconds")


if __name__ == "__main__":
    main()
