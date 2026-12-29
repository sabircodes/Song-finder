"""Step 1: turn a song into a picture of its frequencies over time.

Usage: python step1_spectrogram.py song.mp3
"""

import sys

import matplotlib

matplotlib.use("Agg")  # save to a file, no window needed
import matplotlib.pyplot as plt
from engine.audio import  SAMPLE_RATE,WINDOW,load_audio, make_spectrogram







def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python step1_spectrogram.py song.mp3")

    audio = load_audio(sys.argv[1])
    if len(audio) < WINDOW:
        sys.exit("This file is too short.")
    freqs, times, loudness = make_spectrogram(audio)

    print(f"Length: {len(audio) / SAMPLE_RATE:.1f} seconds")
    print(f"Grid: {loudness.shape[0]} frequencies x {loudness.shape[1]} time slices")

    plt.figure(figsize=(12, 5))
    plt.pcolormesh(
        times, freqs, loudness, shading="auto", cmap="magma",
        vmin=loudness.max() - 80, vmax=loudness.max(),
    )
    plt.xlabel("Time (seconds)")
    plt.ylabel("Frequency (Hz)")
    plt.colorbar(label="Loudness (dB)")
    plt.tight_layout()
    plt.savefig("spectrogram.png", dpi=120)
    print("Saved spectrogram.png")


if __name__ == "__main__":
    main()
