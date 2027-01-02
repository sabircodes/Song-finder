"""Step 7: how often is the right song named as noise gets louder?

Takes 200 random clips from stored songs and one clip from each song in music/holdout,
which is not in the database. Adds white noise at several levels and counts the answers.
The last two rows imitate a phone playing the song in a room. That is still not a real recording.

Usage, from backend: python -m tests.accuracy
                     python -m tests.accuracy 8    (different random clips)
"""

import hashlib
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

from app import db
from engine.audio import SAMPLE_RATE, load_audio
from engine.matcher import MIN_VOTES, find_match
from step4_match import CLIP_SECONDS, fingerprint_audio

STORED_CLIPS = 200
LENGTH = CLIP_SECONDS * SAMPLE_RATE
# how much louder the music is than the noise, in dB. 0 = equally loud, None = no noise
LEVELS = [None, 10, 5, 0, -5, -10]
# (name, noise level, played through a phone in a room?)
TESTS = [("no noise" if level is None else f"{level:+} dB", level, False) for level in LEVELS]
TESTS += [("phone", None, True), ("phone, +10 dB", 10, True)]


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


def play_in_room(clip, noise_rng):
    """Imitate a small speaker in a room: no deep bass, and an echo as strong as the music."""
    speaker = butter(2, [400, 5000], "band", fs=SAMPLE_RATE, output="sos")
    time = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
    echo = noise_rng.normal(0, 1, len(time)) * np.exp(-6.9 * time / 0.4)  # gone after 0.4 seconds
    echo /= np.sqrt(np.sum(echo**2))
    echo[0] += 1  # the sound that reaches the microphone directly
    return fftconvolve(sosfilt(speaker, clip), echo)[: len(clip)]


def top_result(conn, clip):
    """Return (song_id, votes) for the best result, before the minimum is applied."""
    fingerprints = fingerprint_audio(clip)
    results = find_match(fingerprints, db.load_index(conn, [h for h, _ in fingerprints]))
    return (results[0][0][0], results[0][1]) if results else (None, 0)


def run_test(job):
    """Run one row of the table. Each row runs in its own process, so the whole test is quicker."""
    (name, level, in_room), clips, others, seed = job
    noise_rng = np.random.default_rng(seed)

    def change(clip):
        return add_noise(play_in_room(clip, noise_rng) if in_room else clip, level, noise_rng)

    with db.connect() as conn:
        found = [(song_id, *top_result(conn, change(clip))) for clip, song_id in clips]
        lucky = [top_result(conn, change(clip))[1] for clip in others]
    right = sum(votes >= MIN_VOTES and song_id == answer for song_id, answer, votes in found)
    none = sum(votes < MIN_VOTES for _, _, votes in found)
    wrong = len(clips) - right - none
    rejected = sum(votes < MIN_VOTES for votes in lucky)
    return (
        f"{name:>14} | {right / len(clips):6.1%} | {wrong / len(clips):10.1%} | "
        f"{none / len(clips):8.1%} || {rejected:10} of {len(others):<7} | {max(lucky)}"
    )


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    rng = random.Random(seed)
    with db.connect() as conn:
        known = db.get_song_ids(conn)
    files = [*sorted(Path("music").glob("*.mp3")), *sorted(Path("music/fma").glob("*.mp3"))]
    stored = [(p, known[c]) for p in files if (c := checksum(p)) in known]
    unknown = [p for p in sorted(Path("music/holdout").glob("*.mp3")) if checksum(p) not in known]

    clips = [(cut(p, rng), song_id) for p, song_id in rng.sample(stored, STORED_CLIPS)]
    others = [cut(p, rng) for p in unknown]
    print(f"{len(known)} songs stored. {len(clips)} clips from stored songs, {len(others)} from others.")
    print(f"Minimum votes: {MIN_VOTES}\n")
    print("Music vs noise | right  | wrong song | no match || not stored: no match | most lucky votes")
    jobs = [(test, clips, others, [seed, number]) for number, test in enumerate(TESTS)]
    with ProcessPoolExecutor(4) as pool:
        for row in pool.map(run_test, jobs):
            print(row)


if __name__ == "__main__":
    main()
