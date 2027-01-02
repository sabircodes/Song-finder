"""Step 6a: download random songs from the Free Music Archive dataset (fma_small).

The full zip is 7.7 GB, so this fetches only the files it needs from inside it.
Songs to store go in music/fma. Songs kept out of the database go in music/holdout.

Usage: python step6_download.py
"""

import bz2
import csv
import io
import random
import sys
import time
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://os.unil.cloud.switch.ch/fma/"
STORED = 1000
HOLDOUT = 50
SPARE = 15  # a few files in the dataset are broken
COLUMNS = ["track_id", "track_title", "artist_name", "license_title", "track_url"]


def fetch(url, start, end):
    """Download bytes start to end (included), trying three times."""
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                if reply.status != 206:
                    raise OSError("the server sent the whole file instead of a part")
                return reply.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2)


class RemoteFile(io.RawIOBase):
    """Lets Python's zipfile read a zip that is still on the server."""

    def __init__(self, url):
        self.url, self.position = url, 0
        head = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(head, timeout=60) as reply:
            self.size = int(reply.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer):
        if self.position >= self.size:
            return 0
        end = min(self.position + len(buffer), self.size) - 1
        data = fetch(self.url, self.position, end)
        buffer[: len(data)] = data
        self.position += len(data)
        return len(data)


def open_remote_zip(name):
    return zipfile.ZipFile(io.BufferedReader(RemoteFile(BASE + name), 4 * 1024 * 1024))


def download(info, target):
    """Fetch one file from inside fma_small.zip and check it arrived intact."""
    if target.exists():
        return
    # a zip entry is: 30 fixed bytes, a name, some extra bytes, then the file itself
    start = info.header_offset
    data = fetch(BASE + "fma_small.zip", start, start + 30 + 1024 + info.compress_size)
    skip = 30 + int.from_bytes(data[26:28], "little") + int.from_bytes(data[28:30], "little")
    data = data[skip : skip + info.compress_size]
    if info.compress_type == zipfile.ZIP_BZIP2:
        data = bz2.decompress(data)
    if zlib.crc32(data) != info.CRC:
        raise OSError(f"{target.name} was damaged on the way")
    target.write_bytes(data)


def main():
    stored, holdout = Path("music/fma"), Path("music/holdout")
    stored.mkdir(parents=True, exist_ok=True)
    holdout.mkdir(parents=True, exist_ok=True)

    with open_remote_zip("fma_small.zip") as archive:
        songs = sorted(
            (i for i in archive.infolist() if i.filename.endswith(".mp3")),
            key=lambda i: i.filename,
        )
    random.Random(42).shuffle(songs)  # the same seed picks the same songs every time
    chosen = songs[: STORED + SPARE + HOLDOUT]
    print(f"{len(songs)} songs in the dataset, downloading {len(chosen)}", flush=True)

    details = Path("music/fma_tracks.csv")
    if not details.exists():
        wanted = {str(int(Path(i.filename).stem)) for i in chosen}
        csv.field_size_limit(10**9)
        with open_remote_zip("fma_metadata.zip") as archive:
            with archive.open("fma_metadata/raw_tracks.csv") as raw:
                rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline=""))
                kept = [{c: r[c] for c in COLUMNS} for r in rows if r["track_id"] in wanted]
        with details.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, COLUMNS)
            writer.writeheader()
            writer.writerows(kept)
        print(f"Saved titles and licences for {len(kept)} songs", flush=True)

    jobs = []
    for n, info in enumerate(chosen):
        folder = holdout if n < HOLDOUT else stored
        jobs.append((info, folder / f"{int(Path(info.filename).stem):06}.mp3"))
    with ThreadPoolExecutor(4) as pool:
        for n, _ in enumerate(pool.map(lambda job: download(*job), jobs), 1):
            if n % 100 == 0:
                print(f"{n} of {len(jobs)}", flush=True)
    print("Done")


if __name__ == "__main__":
    sys.exit(main())
