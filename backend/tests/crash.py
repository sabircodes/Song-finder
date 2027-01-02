"""Kill the worker halfway through saving a song, and check that the retry leaves no mess.

Usage (from backend, with Docker running): python -m tests.crash music/holdout/SOME_SONG.mp3
The song must not be stored yet. It is removed again at the end. Takes about 3 minutes, because the
queue waits before it decides that a worker is really gone.
"""

import json
import subprocess
import sys
import time
import urllib.request
import uuid

from app import db
from app.audio import fingerprint_audio
from engine.audio import load_audio

API = "http://127.0.0.1:8000"
KEY = "dev-admin-key"


def upload(path):
    mark = uuid.uuid4().hex
    body = b""
    for name, value in (("title", "crash test"), ("artist", "test"), ("license", "test")):
        body += f'--{mark}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    body += f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="a"\r\n\r\n'.encode()
    body += open(path, "rb").read() + f"\r\n--{mark}--\r\n".encode()
    headers = {"X-Admin-Key": KEY, "Content-Type": f"multipart/form-data; boundary={mark}"}
    return json.load(urllib.request.urlopen(urllib.request.Request(f"{API}/songs", body, headers)))


def wait_until(check, seconds, what):
    end = time.time() + seconds
    while not check():
        if time.time() > end:
            sys.exit(f"Gave up waiting: {what}")
        time.sleep(0.5)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    expected = len(fingerprint_audio(load_audio(sys.argv[1])))

    with db.connect() as conn, db.connect() as blocker:
        conn.autocommit = True
        # Hold a lock so the worker gets stuck in the middle of its transaction
        db.block_saving(blocker)
        reply = upload(sys.argv[1])
        if reply["job_id"] is None:
            sys.exit("This song is already stored. Choose another one.")
        song_id = reply["song_id"]
        try:
            wait_until(lambda: db.is_saving_blocked(conn), 30, "the worker to start saving")
            subprocess.run(["docker", "compose", "kill", "worker"], check=True, capture_output=True)
            blocker.rollback()  # let go of the lock
            wait_until(lambda: not db.is_saving_blocked(conn), 30, "the dead worker to disconnect")
            print(f"After the crash: {db.count_fingerprints(conn, song_id)} fingerprints, "
                  f"song is {db.get_status(conn, song_id)}")

            subprocess.run(["docker", "compose", "start", "worker"], check=True, capture_output=True)
            began = time.time()
            wait_until(lambda: db.get_status(conn, song_id) == "ready", 240, "the retry")
            found = db.count_fingerprints(conn, song_id)
            print(f"After the retry ({time.time() - began:.0f} seconds later): {found} fingerprints, "
                  f"expected {expected}")
            print("PASSED" if found == expected else "FAILED")
        finally:
            blocker.rollback()
            db.delete_song(conn, song_id)


if __name__ == "__main__":
    main()
