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

### Day 8: a silent clip was named as a song

- **What broke:** `POST /recognize` answered a completely silent clip with a song and 100 votes, and took 5.5 seconds.
- **Why:** in silence every point is equally loud, so every point counted as "the loudest nearby". That made 54,378 peaks. `MAX_DROP_DB` did not help, because it only compares points with the loudest point in the same clip.
- **Fix:** added `SILENCE_DB = -90` in `engine/peaks.py`, so a peak must also be louder than a fixed level. Silence now gives 0 peaks and "no match" in about 0.1 seconds. Only 6 of 1,022 songs lose a few peaks, so the stored songs were not reloaded.
- **Lesson:** test strange inputs, such as silence, and not just normal ones.

### Queue: a crashed job was not picked up again

- **What broke:** I killed the worker while it saved a song and started it again. Nothing was half-saved, but the retry had still not happened after more than 6 minutes.
- **Why:** the queue only looks for unfinished jobs between two waits for new work, and an idle worker waits up to 405 seconds.
- **Fix:** start the worker with `--worker-ttl 45 --maintenance-interval 30`, so it checks every 30 seconds. The retry then came 93 seconds after the restart. Most of that is the time the queue waits before it decides that a worker is really gone.

### Phone playback gave "no match"

- **What broke:** I played a stored song on my phone next to the laptop, and the app said "no match".
- **Likely cause:** echo, a small speaker and noise spoil many fingerprints, and there were too few to begin with. I had no recording to check, so I added a simulated phone in a room to `tests/accuracy.py`. With +10 dB noise, only 79% of clips were found.
- **Fix:** `NEIGHBORHOOD` from 20 to 15 (more peaks) and `FAN_OUT` from 5 to 10 (more pairs). That also brings more lucky votes, so `MIN_VOTES` went from 7 to 15.
- **Cost:** 3.4 times more fingerprints, and a slower search.
- **Result:** not solved. Songs played on a real speaker still often fail. One possible cause, not proven: Bluetooth earbuds were connected, and their microphone filters out music.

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

### Day 6: search time at 100 and 1,000 songs

200 random 5-second clips at each size, on my laptop. The library is 7 full songs plus random 30-second clips from the Free Music Archive (`fma_small`).

| Measure | 100 songs | 1,000 songs |
|---|---|---|
| Fingerprints stored | 524,200 | 3,444,523 |
| Data + indexes | 22 + 20 MB | 146 + 98 MB |
| Lookup and voting, middle | 3.3 ms | 10.0 ms |
| Lookup and voting, 95th percentile | 4.7 ms | 29.4 ms |
| With fingerprinting the clip, middle | 6.4 ms | 14.2 ms |
| With fingerprinting the clip, 95th percentile | 9.2 ms | 33.3 ms |

These times leave out reading the audio file and sending it over the internet. At 1,000 songs, `EXPLAIN ANALYZE` still shows the index being used.

### Day 7: accuracy with noise

1,000 songs stored, `MIN_VOTES = 7`. 200 random 5-second clips from stored songs, and 50 clips from songs that are not stored. White noise was added by the computer. At +10 dB the music is louder than the noise, at 0 dB they are equally strong.

| Music vs noise | Right song | Wrong song | No match | Not stored: "no match" |
|---|---|---|---|---|
| No noise | 100.0% | 0.0% | 0.0% | 50 of 50 |
| +10 dB | 90.5% | 0.5% | 9.0% | 50 of 50 |
| +5 dB | 78.5% | 0.0% | 21.5% | 50 of 50 |
| 0 dB | 46.5% | 0.5% | 53.0% | 50 of 50 |
| -5 dB | 17.5% | 0.0% | 82.5% | 50 of 50 |
| -10 dB | 1.0% | 0.0% | 99.0% | 50 of 50 |

- Songs that are not stored got at most 6 lucky votes, so the minimum of 7 still holds, but only just.
- The clips were cut from the same files that were stored. Real phone recordings are not tested yet and will be harder.

### Day 8: `POST /recognize`

Random 5-second WAV clips sent to the running API, 1,000 songs stored, on my laptop. Two runs:

| Measure | Run 1 | Run 2 |
|---|---|---|
| Stored song named correctly | 100 of 100 | 100 of 100 |
| Not stored: "no match" | 50 of 50 | 50 of 50 |
| Whole request, middle | 112 ms | 103 ms |
| Whole request, 95th percentile | 215 ms | 122 ms |

- The same clip as WAV, WebM, M4A, MP3 and OGG gave the same song and position.
- The position can be wrong when a song repeats itself. In run 2, 2 of 100 clips named the right song but a different place in it (up to 18.8 seconds off).

### Queue: killing the worker in the middle of saving

`python -m tests.crash`, one song that was not stored before:

| Moment | Fingerprints stored |
|---|---|
| After killing the worker | 0 |
| After the automatic retry | 3,530, exactly the expected number |

### Accuracy after the silence fix

Ran `tests/accuracy.py` again with `SILENCE_DB` in place. Every percentage is the same as on day 7.

### Limits

- The 11th clip in a minute gets a 429. Sending a made-up address in `X-Forwarded-For` does not get around it.
- With Redis stopped, finding a song still works, but took 8 seconds instead of about 0.1.

### New engine settings for phone recordings

1,000 songs, 200 clips from stored songs, same random clips before and after. "Phone" is simulated: less bass and an echo as strong as the music.

| Test | Right before | Right after | Right after, other clips |
|---|---|---|---|
| No noise | 100.0% | 100.0% | 99.5% |
| +10 dB | 91.0% | 97.0% | 92.0% |
| +5 dB | 74.5% | 83.0% | 79.0% |
| 0 dB | 51.5% | 59.0% | 60.0% |
| -5 dB | 16.5% | 21.0% | 24.5% |
| -10 dB | 0.5% | 1.5% | 2.5% |
| Phone | 95.0% | 99.0% | 95.0% |
| Phone, +10 dB | 79.0% | 91.5% | 88.5% |

| Measure | Before | After |
|---|---|---|
| Peaks per second (one song) | 24.2 | 41.9 |
| Fingerprints stored | 3,444,523 | 11,767,536 |
| Data + indexes | 146 + 98 MB | 497 + 217 MB |
| Lookup and voting, middle | 10.0 ms | 55.6 ms |
| Lookup and voting, 95th percentile | 29.4 ms | 98.2 ms |
| Whole request, middle | about 105 ms | 162 ms |

Choosing the minimum: 1,200 clips from the 50 songs that are not stored, half of them with the phone effect. At 15 votes, 4 clips got a wrong name (0.3%). At 20 votes, none did, but the phone test with noise lost about 4 more points.

## Ideas
