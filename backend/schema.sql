CREATE TABLE songs (
  id          SERIAL PRIMARY KEY,
  title       TEXT NOT NULL,
  artist      TEXT NOT NULL,
  license     TEXT NOT NULL,
  source_url  TEXT,
  checksum    TEXT UNIQUE NOT NULL,
  status      TEXT NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending', 'ready', 'failed'))
);

CREATE TABLE fingerprints (
  hash     BIGINT  NOT NULL,
  song_id  INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
  t        INTEGER NOT NULL
);

CREATE INDEX idx_fingerprints_hash ON fingerprints (hash);
CREATE INDEX idx_fingerprints_song ON fingerprints (song_id);
