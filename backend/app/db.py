"""All SQL lives in this file."""

from collections import defaultdict

import psycopg

from app.config import DATABASE_URL

LOOKUP = "SELECT hash, song_id, t FROM fingerprints WHERE hash = ANY(%s)"


def connect():
    return psycopg.connect(DATABASE_URL, connect_timeout=5)


def save_song(conn, title, artist, license, checksum, fingerprints, source_url=None):
    """Save a song and its fingerprints. Saving the same file again replaces them."""
    with conn.transaction():  # everything below is saved together, or not at all
        song_id = conn.execute(
            """
            INSERT INTO songs (title, artist, license, checksum, source_url)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (checksum) DO UPDATE SET title = EXCLUDED.title
            RETURNING id
            """,
            (title, artist, license, checksum, source_url),
        ).fetchone()[0]
        save_fingerprints(conn, song_id, fingerprints)
    return song_id


def save_fingerprints(conn, song_id, fingerprints):
    """Replace a song's fingerprints and mark it ready, all together or not at all."""
    with conn.transaction():
        # The UPDATE comes first because it locks the song's row: if two workers ever get
        # the same song, the second waits here. Nobody sees 'ready' until the end.
        conn.execute("UPDATE songs SET status = 'ready' WHERE id = %s", (song_id,))
        conn.execute("DELETE FROM fingerprints WHERE song_id = %s", (song_id,))
        # COPY sends all rows in one go, much faster than one INSERT per row
        with conn.cursor().copy("COPY fingerprints (hash, song_id, t) FROM STDIN") as copy:
            for hash_value, t in fingerprints:
                copy.write_row((hash_value, song_id, t))


def add_pending_song(conn, title, artist, license, checksum, source_url):
    """Save a song without fingerprints. Returns (id, status); the same file is stored once."""
    return conn.execute(
        """
        INSERT INTO songs (title, artist, license, checksum, source_url)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (checksum) DO UPDATE
          SET status = CASE WHEN songs.status = 'ready' THEN 'ready' ELSE 'pending' END
        RETURNING id, status
        """,
        (title, artist, license, checksum, source_url),
    ).fetchone()


def get_status(conn, song_id):
    row = conn.execute("SELECT status FROM songs WHERE id = %s", (song_id,)).fetchone()
    return row[0] if row else None


def mark_failed(conn, song_id):
    conn.execute("UPDATE songs SET status = 'failed' WHERE id = %s AND status = 'pending'", (song_id,))


def list_songs(conn):
    """Return every song that can be recognized."""
    names = ("id", "title", "artist", "license", "source_url")
    rows = conn.execute(
        "SELECT id, title, artist, license, source_url FROM songs "
        "WHERE status = 'ready' ORDER BY artist, title"
    )
    return [dict(zip(names, row)) for row in rows]


def load_index(conn, hashes):
    """Return {hash: [(song_id, t), ...]} for only the hashes in the clip."""
    index = defaultdict(list)
    for hash_value, song_id, t in conn.execute(LOOKUP, (list(set(hashes)),)):
        index[hash_value].append((song_id, t))
    return index


def get_title(conn, song_id):
    return conn.execute("SELECT title FROM songs WHERE id = %s", (song_id,)).fetchone()[0]


def get_song(conn, song_id):
    """Return the details shown to the user, as a dictionary."""
    names = ("id", "title", "artist", "license", "source_url")
    row = conn.execute(
        "SELECT id, title, artist, license, source_url FROM songs WHERE id = %s", (song_id,)
    ).fetchone()
    return dict(zip(names, row))


def get_song_ids(conn):
    """Return {checksum: song_id} for every song that is ready."""
    return dict(conn.execute("SELECT checksum, id FROM songs WHERE status = 'ready'"))


def count_rows(conn):
    """Return (number of songs, number of fingerprints)."""
    return conn.execute(
        "SELECT (SELECT count(*) FROM songs), (SELECT count(*) FROM fingerprints)"
    ).fetchone()


def size_mb(conn):
    """Return the size of the fingerprints table and of its indexes, in MB."""
    table, indexes = conn.execute(
        "SELECT pg_table_size('fingerprints'), pg_indexes_size('fingerprints')"
    ).fetchone()
    return table / 1024**2, indexes / 1024**2


def update_statistics(conn):
    """Help PostgreSQL choose the fastest way to search after a big load."""
    conn.execute("ANALYZE fingerprints")


def explain_lookup(conn, hashes):
    """Return PostgreSQL's own description of how it runs the lookup."""
    rows = conn.execute("EXPLAIN ANALYZE " + LOOKUP, (list(set(hashes)),))
    return "\n".join(row[0][:110] for row in rows)  # cut the long list of hashes


def delete_song(conn, song_id):
    """Delete a song. Its fingerprints go too, because of ON DELETE CASCADE."""
    conn.execute("DELETE FROM songs WHERE id = %s", (song_id,))


# The next three are only used by tests/crash.py


def count_fingerprints(conn, song_id):
    return conn.execute(
        "SELECT count(*) FROM fingerprints WHERE song_id = %s", (song_id,)
    ).fetchone()[0]


def block_saving(conn):
    """Stop everyone else from changing fingerprints until this connection lets go."""
    conn.execute("LOCK TABLE fingerprints IN EXCLUSIVE MODE")


def is_saving_blocked(conn):
    """True while another connection is waiting to change fingerprints."""
    return conn.execute(
        "SELECT EXISTS (SELECT 1 FROM pg_locks "
        "WHERE relation = 'fingerprints'::regclass AND NOT granted)"
    ).fetchone()[0]
