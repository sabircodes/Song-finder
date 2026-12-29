# Notes

## Bugs

### Day 2: `ModuleNotFoundError: No module named 'backend'`

- **What broke:** `step1_spectrogram.py` crashed on startup after I moved the audio functions into `engine/audio.py`.
- **Why:** I imported them with `from backend.engine.audio import ...`. When Python runs a script, it looks for modules in the folder the script is in. That folder is `backend/`, so Python could see `engine` but not `backend` itself.
- **Fix:** changed the import to `from engine.audio import ...`.

### Day 2: time and frequency swapped in `find_peaks`

- **What broke:** `find_peaks` returned `(frequency, time)` instead of `(time, frequency)`. There was no error message. A test grid with one loud point at time 50, frequency 300 returned `[(300, 50)]` instead of `[(50, 300)]`.
- **Why:** `np.argwhere` returns positions in the same order as the grid's axes. `loudness` is `[frequency][time]`, so each position is `(frequency, time)`, but my loop unpacked it as `for t, f in positions`.
- **Fix:** changed the loop to `for f, t in positions`. The returned pair stayed `(int(t), int(f))`.

### Day 3: sorted list saved under the wrong name in `make_fingerprints`

- **What broke:** some pairs had negative time gaps, such as `-4`. There was no error message.
- **Why:** I wrote `peak = sorted(peaks)`, but the loops used `peaks`. `sorted()` returns a new list and leaves the original alone, so the loops were still going through unsorted peaks.
- **Fix:** changed it to `peaks = sorted(peaks)`. A small test with peaks deliberately out of order showed the problem.

## Measurements

### Day 2: peaks per second

One song, 251.8 seconds long, with `MAX_DROP_DB = 50`:

| `NEIGHBORHOOD` | Peaks per second |
|---|---|
| 15 | 41.9 |
| 17 | 33.7 |
| 20 (chosen) | 24.2 |
| 25 | 15.8 |

The target was roughly 20. Only one song was tested, so other songs may differ.

### Day 3: fingerprints

Same song, with `FAN_OUT = 5`:

| Measure | Result |
|---|---|
| Fingerprints | 30,480 (121.1 per second) |
| Different hash values | 29,176 |
| Pairs with a gap of 0, before `MIN_GAP` | 25.6% |
| Pairs with a gap of 0, after `MIN_GAP = 1` | 0% |

Two separate runs gave identical fingerprints.

## Ideas
