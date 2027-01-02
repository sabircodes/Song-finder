# Bugs and test results

This is the project's diary. Part 1 tells what broke and how it was fixed. Part 2 has every test result.

**Words to know**

| Word | Meaning |
|---|---|
| **Peak** | One of the loudest dots in the picture of a sound |
| **Fingerprint** | A number made from two peaks and the wait between them |
| **Vote** | One fingerprint that matches a song and agrees on the place in it |
| **Lucky votes** | Votes a wrong song gets by chance |
| **dB** | How much louder the music is than the noise. +10 is a little noise, 0 is equally loud, -10 is mostly noise |
| **Middle** | Half of the tries were faster than this, half were slower |
| **95th percentile** | 95 of 100 tries were at least this fast |

---

# Part 1: Bugs

## 1. Python could not find my folder

- **What went wrong:** the program stopped at once and said `No module named 'backend'`.
- **Why:** I told Python to look for a folder called `backend`, but it was already standing inside that folder. It is like looking for your house while you are inside it.
- **Fix:** I wrote `from engine.audio import ...` instead of `from backend.engine.audio import ...`.
- **Lesson:** Python looks for files starting from the folder the script is in.

## 2. Time and note were swapped

- **What went wrong:** the peak finder gave (note, time) instead of (time, note). There was no error, just wrong answers.
- **Why:** the picture is stored with the note first, but I read it as if the time came first.
- **Fix:** I changed `for t, f in positions` to `for f, t in positions`.
- **How it was found:** a tiny test with one loud dot at time 50, note 300. The answer came back as 300, 50.
- **Lesson:** small tests with a known answer catch bugs that give no error.

## 3. The sorted list had the wrong name

- **What went wrong:** some waits between two notes were below zero, such as -4. That means the second note came before the first!
- **Why:** I saved the sorted list as `peak`, but the loop used `peaks`, which was still unsorted. They differ by one letter.
- **Fix:** `peaks = sorted(peaks)`.
- **Lesson:** `sorted()` makes a new list. It does not change the old one.

## 4. Two seconds of waiting for nothing

- **What went wrong:** every script waited about 2 seconds before it could talk to the database.
- **Why:** the address was `localhost`. Windows probably tried one door first (IPv6), waited, and then tried the right door (IPv4).
- **Fix:** I wrote the right door directly: `127.0.0.1`. Connecting went from 2.1 seconds to 0.02.
- **Lesson:** find out which step is slow before you fix anything.

## 5. Silence was named as a song

- **What went wrong:** a clip with no sound at all was named as a song, with 100 votes. It also took 5.5 seconds.
- **Why:** ask a room of people who are all the same height, "Who is the tallest?" and everyone says "me!" In silence every dot is equally loud, so 54,378 dots all counted as the loudest.
- **Fix:** a dot must now also be louder than a fixed level (`SILENCE_DB = -90`). Silence now gives no dots and "No match", in about 0.1 seconds.
- **Did the songs have to be saved again?** No. Only 6 of 1,022 songs lost a few dots.
- **Lesson:** test strange things, such as silence, and not only normal ones.

## 6. The worker slept too long

- **What went wrong:** I stopped the worker while it was saving a song, then started it again. Nothing was half-saved, which was good. But after more than 6 minutes it still had not tried the song again.
- **Why:** a worker with nothing to do sleeps for up to 405 seconds before it checks for unfinished jobs.
- **Fix:** it now wakes up every 30 seconds to check (`--worker-ttl 45 --maintenance-interval 30`). The song was finished 93 seconds after the restart. Most of that time is the queue making sure the old worker is really gone.
- **Lesson:** having a "try again" is not enough. Break it on purpose and see if it works.

## 7. Songs played on a speaker are often not found (NOT FIXED)

- **What goes wrong:** I played a song that is in the library on my phone, and the app said "No match".
- **Why, probably:** a small speaker loses the low notes, and the room adds echo and noise. That spoils many fingerprints.
- **What I tried:** I made the computer pretend to be a phone in a room. Only 79% of clips were found. So I kept more dots (`NEIGHBORHOOD` from 20 to 15) and made more pairs (`FAN_OUT` from 5 to 10). More fingerprints also bring more lucky votes, so the minimum went from 7 to 15 votes.
- **The price:** 3.4 times more fingerprints, and a slower search.
- **Result:** the pretend phone got better (91.5%), but real speakers still often fail.
- **Another possible reason, not proven:** Bluetooth earbuds were connected, and their microphone removes music.
- **Next step, one day:** collect real recordings and see where the fingerprints get lost.

---

# Part 2: Test results

Everything was measured on my laptop. The clips were cut from the same files that are stored, which makes the tests easier than real life.

## The newest results

### Before and after making more fingerprints

1,000 songs, 200 clips from stored songs, same random clips before and after. "Phone" is pretend: the computer removes the low notes and adds a strong echo.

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

**Why 15 votes?** I tested 1,200 clips from the 50 songs that are not stored, half of them with the phone effect. At 15 votes, 4 clips got a wrong name (0.3%). At 20 votes, none did, but the phone test with noise lost about 4 more points.

---

## Older results, in the order they were measured

These use the older engine settings: 7 votes at least, and fewer fingerprints.

### How many dots do we keep?

One song, 251.8 seconds long, with `MAX_DROP_DB = 50`:

| `NEIGHBORHOOD` | Peaks per second |
|---|---|
| 15 | 41.9 |
| 17 | 33.7 |
| 20 (chosen first, later 15) | 24.2 |
| 25 | 15.8 |

The target was roughly 20. Only one song was tested, so other songs may differ.

### How many fingerprints does a song make?

Same song, with `FAN_OUT = 5`:

| Measure | Result |
|---|---|
| Fingerprints | 30,480 (121.1 per second) |
| Different hash values | 29,176 |
| Pairs with a gap of 0, before `MIN_GAP` | 25.6% |
| Pairs with a gap of 0, after `MIN_GAP = 1` | 0% |

Two separate runs gave identical fingerprints.

### Does matching work at all?

140 random 5-second clips, 20 from each of 7 songs. The clips were cut from the same files that were stored, with no added noise, so this is the easiest possible test.

| Measure | Result |
|---|---|
| Right song found | 140 of 140 |
| Fewest votes for a right answer | 10 |
| Most votes when the clip's song was left out of the index | 5 |

### How many votes are enough?

`MIN_VOTES = 7`, chosen because lucky matches reached 5 votes and the weakest right answer had 10. Checked on 140 new random clips, made the same way:

| Test | Result |
|---|---|
| Song is stored | 140 of 140 named correctly |
| Song is not stored | 140 of 140 gave "no match" |

Still clean clips with no noise. The minimum was checked again later, with noise.

### Does the database give the same answers?

7 songs, 213,239 fingerprints, on my laptop:

| Measure | Result |
|---|---|
| Same answer as the in-memory version | 140 of 140 random clean clips |
| Lookup and voting, middle value | 6.4 ms |
| Lookup and voting, 95th percentile | 8.9 ms |
| Loading all 7 songs | 21 seconds |
| Rows left behind after a crash halfway through saving | 0 |

Times do not include turning the clip into fingerprints. PostgreSQL can explain how it searched (`EXPLAIN ANALYZE`). It said `Bitmap Index Scan on idx_fingerprints_hash`, so the index is really used.

### How fast is it with more songs?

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

### Does it still work with noise?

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
- The clips were cut from the same files that were stored. Real recordings are harder.

### Does the whole app work, not just the engine?

Random 5-second WAV clips sent to the running API, 1,000 songs stored, on my laptop. Two runs:

| Measure | Run 1 | Run 2 |
|---|---|---|
| Stored song named correctly | 100 of 100 | 100 of 100 |
| Not stored: "no match" | 50 of 50 | 50 of 50 |
| Whole request, middle | 112 ms | 103 ms |
| Whole request, 95th percentile | 215 ms | 122 ms |

- The same clip as WAV, WebM, M4A, MP3 and OGG gave the same song and position.
- The position can be wrong when a song repeats itself. In run 2, 2 of 100 clips named the right song but a different place in it (up to 18.8 seconds off).

### What if the worker stops in the middle?

`python -m tests.crash`, one song that was not stored before:

| Moment | Fingerprints stored |
|---|---|
| After killing the worker | 0 |
| After the automatic retry | 3,530, exactly the expected number |

### Did the silence fix break anything?

Ran `tests/accuracy.py` again with `SILENCE_DB` in place. Every percentage is the same as in the noise test above.

### Do the limits work?

- The 11th clip in a minute gets a 429. Sending a made-up address in `X-Forwarded-For` does not get around it.
- With Redis stopped, finding a song still works, but took 8 seconds instead of about 0.1.

---

# Ideas for later

- Let the admin search an open music library, such as Jamendo, and add songs from the page.
