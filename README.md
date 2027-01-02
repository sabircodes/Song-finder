# Song Finder

Names a song from 5 seconds of sound, and shows why it matched. The recognition engine is written from scratch in Python, without any fingerprinting library.

![Song Finder naming a clip and drawing the matching points](docs/screenshot.png)

- **Listen** with the microphone, or try one of the sample clips
- **Add noise** with a slider and watch when recognition fails
- **See why** a song matched: in the right song, the matching points form a straight line

## How it works

1. **Spectrogram:** turn the sound into a picture of which pitches are loud at each moment.
2. **Peaks:** keep only the loudest points, because they usually survive noise.
3. **Fingerprints:** join each peak to a few later ones. Two pitches and the time between them become one whole number.
4. **Lookup:** find the same numbers in PostgreSQL, using an index.
5. **Vote:** every match votes for a song and a position. In the right song, many votes agree.
6. **Decide:** the song with the most votes wins. With fewer than 15 votes, the answer is "no match".

```
Find a song:  browser -> Caddy -> FastAPI -> PostgreSQL -> answer
Add a song:   admin   -> Caddy -> FastAPI -> Redis queue -> worker -> PostgreSQL
```

## Results

Measured on a laptop with 1,000 songs (11.8 million fingerprints): 7 full songs and 993 clips of 30 seconds.

| Music vs noise | Right song | Wrong song | No match |
|---|---|---|---|
| No noise | 100.0% | 0.0% | 0.0% |
| +10 dB | 97.0% | 0.0% | 3.0% |
| +5 dB | 83.0% | 0.0% | 17.0% |
| 0 dB (equally strong) | 59.0% | 0.0% | 41.0% |
| -5 dB | 21.0% | 0.0% | 79.0% |
| -10 dB | 1.5% | 0.0% | 98.5% |
| Simulated phone in a room | 99.0% | 0.0% | 1.0% |
| Simulated phone in a room, +10 dB | 91.5% | 0.0% | 8.5% |

- 200 random 5-second clips from stored songs at each level. Of 1,200 clips from 50 songs that are not stored, 4 were wrongly named (0.3%).
- Database lookup and voting: 55.6 ms in the middle, 98.2 ms at the 95th percentile. The whole request takes about 0.16 seconds.

**What this does not show:** the clips were cut from the same files that are stored. The noise and the phone-in-a-room effect (less bass and a strong echo) are made by the computer. Real recordings are harder: in first tries, songs played on a speaker were often not recognized. This has not been measured properly yet.

## Run it

You need [Docker](https://www.docker.com/products/docker-desktop/).

```
docker compose up --build
```

Open http://localhost:8080. The API's own test page is at http://localhost:8000/docs.

The library starts empty. Open http://localhost:8080/#admin to add a song (MP3, WAV, FLAC or OGG). The admin key on your own computer is `dev-admin-key`. Or use the command line:

```
curl -H "X-Admin-Key: dev-admin-key" -F "file=@song.mp3" -F "title=My song" -F "artist=Me" -F "license=CC BY" http://localhost:8000/songs
```

To load 1,000 songs from the Free Music Archive, which the sample clips need:

```
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt    # .venv/bin/python on Mac and Linux
.venv/Scripts/python step6_download.py
.venv/Scripts/python step6_load.py 1000
```

To put it online, see [DEPLOY.md](DEPLOY.md).

## Tests

Run these from `backend` with the same Python.

| Command | What it checks |
|---|---|
| `python -m unittest tests.test_engine` | The engine, using made-up songs |
| `python -m tests.accuracy` | The table above |
| `python -m tests.crash SONG.mp3` | Killing the worker while it saves a song leaves no half-saved or repeated data |

## Where things are

| Folder | What is inside |
|---|---|
| `backend/engine` | The recognition engine. It knows nothing about the web or the database |
| `backend/app` | The API, the database code and the worker's job |
| `backend/tests` | Tests and measurements |
| `frontend` | The React page |

Bugs, decisions and every measurement are in [NOTES.md](NOTES.md).

## Limits

- It recognizes the same recording, not covers, live versions or humming.
- It only knows the songs in its library.
- Each person can send 10 clips a minute, of up to 15 seconds and 5 MB.

## Music

Songs come from the [Free Music Archive dataset](https://github.com/mdeff/fma). The sample clips are 5-second excerpts of songs under CC BY and CC BY-SA licences, and the page credits each artist.
