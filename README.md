# Song Finder

Names a song from 5 seconds of sound, and shows why it matched. The recognition engine is written from scratch in Python, without any fingerprinting library.

![Song Finder naming a clip and drawing the matching points](docs/screenshot.png)

- **Listen** with the microphone, or try one of the sample clips
- **Add noise** with a slider and watch when recognition fails
- **See why** a song matched: in the right song, the matching points form a straight line

## How it works

It works like a detective comparing fingerprints. Every song in the library has its own set. The app makes fingerprints for your clip in the same way, and looks for the song they belong to.

1. **Make a picture of the sound (spectrogram).** A Fourier transform finds which notes are playing at each moment and how loud they are.
2. **Keep only the loudest dots (peaks).** They are like mountain tops: noise changes the small hills, but usually not the tops.
3. **Join the dots in pairs (fingerprints).** Two notes and the wait between them are squeezed into one number. One note is in thousands of songs, but an exact pair is much rarer.
4. **Look up the numbers.** PostgreSQL uses an index, like the one at the back of a book, so it does not read everything.
5. **Vote.** Each match votes for a song and a place in it. In the right song, many votes agree on the same place.
6. **Decide.** The song with the most votes wins. With fewer than 15 votes, the answer is "no match".

A song is found straight away, because you are waiting for it. Adding a song is bigger work, so it goes on a list (the queue) and a worker does it in the background.

```
Find a song:  browser -> Caddy -> FastAPI -> PostgreSQL -> answer
Add a song:   admin   -> Caddy -> FastAPI -> Redis queue -> worker -> PostgreSQL
```

## Results

Measured on a laptop with 1,000 songs (11.8 million fingerprints): 7 full songs and 993 clips of 30 seconds.

"dB" says how much louder the music is than the noise. +10 is a little noise, 0 is equally loud, and -10 is mostly noise.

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

Bugs, decisions and every measurement are in [NOTES_BUGS.md](NOTES_BUGS.md).

## Limits

- It recognizes the same recording, not covers, live versions or humming.
- It only knows the songs in its library.
- Each person can send 10 clips a minute, of up to 15 seconds and 5 MB.

## Music

Songs come from the [Free Music Archive dataset](https://github.com/mdeff/fma). The sample clips are 5-second excerpts of songs under CC BY and CC BY-SA licences, and the page credits each artist.
