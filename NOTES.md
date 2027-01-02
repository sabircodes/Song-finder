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

### Day 5: connecting to PostgreSQL took 2 seconds

- **What broke:** nothing failed, but every script waited about 2 seconds before its first query.
- **Why:** the address used `localhost`. The likely cause is that Windows tries the IPv6 address first, but Docker only listens on the IPv4 address `127.0.0.1`, so it waits before falling back.
- **Fix:** changed `localhost` to `127.0.0.1` in `app/config.py`. Connecting went from 2.1 seconds to 0.02 seconds.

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

### Day 4: first matching test, in memory

140 random 5-second clips, 20 from each of 7 songs. The clips were cut from the same files that were stored, with no added noise, so this is the easiest possible test.

| Measure | Result |
|---|---|
| Right song found | 140 of 140 |
| Fewest votes for a right answer | 10 |
| Most votes when the clip's song was left out of the index | 5 |

### Day 4: adding a minimum number of votes

`MIN_VOTES = 7`, chosen because lucky matches reached 5 votes and the weakest right answer had 10. Checked on 140 new random clips, made the same way:

| Test | Result |
|---|---|
| Song is stored | 140 of 140 named correctly |
| Song is not stored | 140 of 140 gave "no match" |

Still clean clips with no noise. Check the minimum again on day 7.

### Day 5: PostgreSQL

7 songs, 213,239 fingerprints, on my laptop:

| Measure | Result |
|---|---|
| Same answer as the in-memory version | 140 of 140 random clean clips |
| Lookup and voting, middle value | 6.4 ms |
| Lookup and voting, 95th percentile | 8.9 ms |
| Loading all 7 songs | 21 seconds |
| Rows left behind after a crash halfway through saving | 0 |

Times do not include turning the clip into fingerprints. `EXPLAIN ANALYZE` shows `Bitmap Index Scan on idx_fingerprints_hash`, so the index is used.

## Ideas
