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
        conn.execute("DELETE FROM fingerprints WHERE song_id = %s", (song_id,))
        # COPY sends all rows in one go, much faster than one INSERT per row
        with conn.cursor().copy("COPY fingerprints (hash, song_id, t) FROM STDIN") as copy:
            for hash_value, t in fingerprints:
                copy.write_row((hash_value, song_id, t))
        conn.execute("UPDATE songs SET status = 'ready' WHERE id = %s", (song_id,))
    return song_id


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
