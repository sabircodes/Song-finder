"""Turn audio into fingerprints. Used by the API, the scripts and (day 9) the worker."""

import subprocess
import tempfile
from pathlib import Path

from engine.audio import SAMPLE_RATE, WINDOW, load_audio, make_spectrogram
from engine.fingerprint import make_fingerprints
from engine.peaks import find_peaks

MAX_CLIP_SECONDS = 15
SPARE_SECONDS = 0.5  # recorders often run slightly over
FORMATS = "wav,mp3,ogg,flac,aac,matroska,webm,mov,mp4,m4a"


class BadClip(Exception):
    """The clip can't be used. The message is safe to show to the user."""


def fingerprint_audio(audio):
    _, _, loudness = make_spectrogram(audio)
    return make_fingerprints(find_peaks(loudness))


def read_clip(data):
    """Turn uploaded bytes, in any common format, into mono audio at SAMPLE_RATE."""
    with tempfile.TemporaryDirectory() as folder:  # deleted when this block ends
        original, wav = Path(folder, "original"), Path(folder, "clip.wav")
        original.write_bytes(data)
        command = ["ffmpeg", "-nostdin", "-v", "error"]
        command += ["-format_whitelist", FORMATS, "-i", str(original)]
        # stop reading after 16 seconds or 20 MB, so a tiny file can't unpack into a huge one
        command += ["-vn", "-t", str(MAX_CLIP_SECONDS + 1), "-fs", "20M", str(wav)]
        try:
            subprocess.run(command, check=True, capture_output=True, timeout=10)
            audio = load_audio(wav)  # the same function the stored songs went through
        except (subprocess.SubprocessError, RuntimeError):
            raise BadClip("This file could not be read as audio.")

    if len(audio) < WINDOW:
        raise BadClip("This clip is too short.")
    if len(audio) > (MAX_CLIP_SECONDS + SPARE_SECONDS) * SAMPLE_RATE:
        raise BadClip(f"Clips can be at most {MAX_CLIP_SECONDS} seconds long.")
    return audio
