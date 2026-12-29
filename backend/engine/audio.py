from math import gcd


import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, spectrogram

SAMPLE_RATE = 11025  # enough to capture sounds up to about 5,500 Hz
WINDOW = 1024        # samples per slice (about 93 ms)
OVERLAP = 512        # each slice shares half its samples with the next


def load_audio(path):
    """Load a file as mono audio at SAMPLE_RATE."""
    audio, rate = sf.read(path, always_2d=True)
    mono = audio.mean(axis=1)
    if rate != SAMPLE_RATE:
        divisor = gcd(rate, SAMPLE_RATE)
        mono = resample_poly(mono, SAMPLE_RATE // divisor, rate // divisor)
    return mono


def make_spectrogram(audio):
    """Return frequencies, times, and loudness in decibels."""
    freqs, times, power = spectrogram(
        audio, fs=SAMPLE_RATE, window="hann", nperseg=WINDOW, noverlap=OVERLAP
    )
    return freqs, times, 10 * np.log10(power + 1e-10)



