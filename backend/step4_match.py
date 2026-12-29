"""Step 4: name a clip by matching it against every song in the music folder.

Usage: python step4_match.py music/song2.mp3 60    (5 seconds, starting at second 60)
       python step4_match.py recording.wav         (the whole file)
"""

import sys
from pathlib import Path

from engine.audio import OVERLAP, SAMPLE_RATE, WINDOW, load_audio, make_spectrogram
from engine.fingerprint import make_fingerprints
from engine.matcher import best_match, build_index, find_match
from engine.peaks import find_peaks

CLIP_SECONDS = 5


def fingerprint_audio(audio):
    _, _, loudness = make_spectrogram(audio)
    return make_fingerprints(find_peaks(loudness))


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)

    clip = load_audio(sys.argv[1])
    if len(sys.argv) == 3:
        start = int(float(sys.argv[2]) * SAMPLE_RATE)
        clip = clip[start : start + CLIP_SECONDS * SAMPLE_RATE]
    if len(clip) < WINDOW:
        sys.exit("This clip is too short.")

    paths = sorted(Path("music").glob("*.mp3"))
    if not paths:
        sys.exit("Put some .mp3 files in the music folder first.")
    print(f"Reading {len(paths)} songs...")
    index = build_index({p.name: fingerprint_audio(load_audio(p)) for p in paths})

    fingerprints = fingerprint_audio(clip)
    match = best_match(fingerprints, index)
    print(f"Answer: {match[0][0] if match else 'no match'}")

    print("Top results:")
    for (name, difference), votes in find_match(fingerprints, index):
        seconds = difference * (WINDOW - OVERLAP) / SAMPLE_RATE
        print(f"{votes:5} votes  {name}  clip starts at {seconds:.1f} seconds")


if __name__ == "__main__":
    main()
