"""Step 2: draw the peaks on top of the spectrogram.

Usage: python step2_peaks.py song.mp3
"""

import sys

import matplotlib

matplotlib.use("Agg")  # save to a file, no window needed
import matplotlib.pyplot as plt

from engine.audio import SAMPLE_RATE, WINDOW, load_audio, make_spectrogram
from engine.peaks import find_peaks

SECONDS_SHOWN = 15  # draw only the start, so single peaks are easy to see


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python step2_peaks.py song.mp3")

    audio = load_audio(sys.argv[1])
    if len(audio) < WINDOW:
        sys.exit("This file is too short.")
    freqs, times, loudness = make_spectrogram(audio)
    peaks = find_peaks(loudness)

    seconds = len(audio) / SAMPLE_RATE
    print(f"Length: {seconds:.1f} seconds")
    print(f"Peaks: {len(peaks)} ({len(peaks) / seconds:.1f} per second)")
    print(f"Same result twice: {peaks == find_peaks(loudness)}")

    # Peaks are grid positions, so look up the real time and frequency of each
    peak_times = [times[t] for t, f in peaks]
    peak_freqs = [freqs[f] for t, f in peaks]

    plt.figure(figsize=(12, 5))
    plt.pcolormesh(
        times, freqs, loudness, shading="auto", cmap="magma",
        vmin=loudness.max() - 80, vmax=loudness.max(),
    )
    plt.colorbar(label="Loudness (dB)")
    plt.scatter(peak_times, peak_freqs, s=25, facecolors="none", edgecolors="cyan")
    plt.xlim(0, min(seconds, SECONDS_SHOWN))
    plt.xlabel("Time (seconds)")
    plt.ylabel("Frequency (Hz)")
    plt.tight_layout()
    plt.savefig("peaks.png", dpi=120)
    print("Saved peaks.png")


if __name__ == "__main__":
    main()
