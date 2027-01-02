"""Step 7: how often is the right song named as noise gets louder?

Takes 200 random clips from stored songs and one clip from each song in music/holdout,
which is not in the database. Adds white noise at several levels and counts the answers.

Usage, from backend: python -m tests.accuracy
"""

import hashlib
import random
from pathlib import Path

import numpy as np

from app import db
from engine.audio import SAMPLE_RATE, load_audio
from engine.matcher import MIN_VOTES, find_match
from step4_match import CLIP_SECONDS, fingerprint_audio

STORED_CLIPS = 200
LENGTH = CLIP_SECONDS * SAMPLE_RATE
# how much louder the music is than the noise, in dB. 0 = equally loud, None = no noise
LEVELS = [None, 10, 5, 0, -5, -10]


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cut(path, rng):
    audio = load_audio(path)
    start = rng.randrange(max(1, len(audio) - LENGTH))
    return audio[start : start + LENGTH]


def add_noise(clip, level, noise_rng):
    if level is None:
        return clip
    loudness = np.sqrt(np.mean(clip**2))  # average strength of the music
    return clip + noise_rng.normal(0, loudness / 10 ** (level / 20), len(clip))


def top_result(conn, clip):
    """Return (song_id, votes) for the best result, before the minimum is applied."""
    fingerprints = fingerprint_audio(clip)
    results = find_match(fingerprints, db.load_index(conn, [h for h, _ in fingerprints]))
    return (results[0][0][0], results[0][1]) if results else (None, 0)


def main():
    rng, noise_rng = random.Random(7), np.random.default_rng(7)
    with db.connect() as conn:
        known = db.get_song_ids(conn)
        files = [*sorted(Path("music").glob("*.mp3")), *sorted(Path("music/fma").glob("*.mp3"))]
        stored = [(p, known[c]) for p in files if (c := checksum(p)) in known]
        unknown = [p for p in sorted(Path("music/holdout").glob("*.mp3")) if checksum(p) not in known]

        clips = [(cut(p, rng), song_id) for p, song_id in rng.sample(stored, STORED_CLIPS)]
        others = [cut(p, rng) for p in unknown]
        print(f"{len(known)} songs stored. {len(clips)} clips from stored songs, {len(others)} from others.")
        print(f"Minimum votes: {MIN_VOTES}\n")
        print("Music vs noise | right | wrong song | no match || not stored: no match | most lucky votes")

        for level in LEVELS:
            right = wrong = none = 0
            for clip, song_id in clips:
                found, votes = top_result(conn, add_noise(clip, level, noise_rng))
                if votes < MIN_VOTES:
                    none += 1
                elif found == song_id:
                    right += 1
                else:
                    wrong += 1
            lucky = [top_result(conn, add_noise(c, level, noise_rng))[1] for c in others]
            rejected = sum(votes < MIN_VOTES for votes in lucky)
            name = "no noise" if level is None else f"{level:+} dB"
            print(
                f"{name:>14} | {right / len(clips):5.1%} | {wrong / len(clips):10.1%} | "
                f"{none / len(clips):8.1%} || {rejected:10} of {len(others):<7} | {max(lucky)}"
            )


if __name__ == "__main__":
    main()
