"""Small, fast checks of the engine with answers we already know. No Docker or music needed.

Usage (from backend): python -m unittest tests.test_engine
"""

import unittest

import numpy as np

from app.audio import fingerprint_audio
from engine.audio import SAMPLE_RATE
from engine.fingerprint import MAX_GAP, make_fingerprints, pack
from engine.matcher import best_match, build_index
from engine.peaks import find_peaks


def fake_song(seed, seconds=20):
    """Random notes, four per second, so every seed gives a different song."""
    rng = np.random.default_rng(seed)
    time = np.arange(SAMPLE_RATE // 4) / SAMPLE_RATE
    notes = [
        sum(np.sin(2 * np.pi * pitch * time) for pitch in rng.uniform(200, 5000, 3))
        for _ in range(seconds * 4)
    ]
    return np.concatenate(notes)


class Peaks(unittest.TestCase):
    def test_a_peak_is_time_then_frequency(self):
        loudness = np.full((513, 100), -80.0)
        loudness[300, 50] = 0  # frequency row 300, time 50
        self.assertEqual(find_peaks(loudness), [(50, 300)])

    def test_silence_has_no_peaks(self):
        self.assertEqual(find_peaks(np.full((513, 100), -100.0)), [])


class Fingerprints(unittest.TestCase):
    def test_different_pairs_get_different_hashes(self):
        pairs = {(f1, f2, gap) for f1 in (0, 1, 512) for f2 in (0, 1, 512) for gap in (1, 2, 63)}
        self.assertEqual(len({pack(*pair) for pair in pairs}), len(pairs))

    def test_order_of_peaks_does_not_matter(self):
        peaks = [(5, 10), (1, 20), (9, 30)]
        self.assertEqual(make_fingerprints(peaks), make_fingerprints(peaks[::-1]))

    def test_same_moment_and_far_apart_are_not_paired(self):
        self.assertEqual(make_fingerprints([(0, 1), (0, 2)]), [])
        self.assertEqual(make_fingerprints([(0, 1), (MAX_GAP + 1, 2)]), [])


class Matching(unittest.TestCase):
    def setUp(self):
        self.index = build_index({seed: fingerprint_audio(fake_song(seed)) for seed in range(5)})

    def test_finds_the_song_and_the_position(self):
        clip = fake_song(3)[8 * SAMPLE_RATE : 13 * SAMPLE_RATE]
        (song, steps), _ = best_match(fingerprint_audio(clip), self.index)
        self.assertEqual(song, 3)
        self.assertAlmostEqual(steps * 512 / SAMPLE_RATE, 8, delta=0.1)

    def test_unknown_song_is_no_match(self):
        self.assertIsNone(best_match(fingerprint_audio(fake_song(99, 5)), self.index))


if __name__ == "__main__":
    unittest.main()
