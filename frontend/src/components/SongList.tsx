import { useState } from 'react'
import { getSongs, type Song } from '../api/client'

const SHOWN = 50

export default function SongList() {
  const [songs, setSongs] = useState<Song[] | null>(null)
  const [problem, setProblem] = useState('')
  const [search, setSearch] = useState('')

  function open(event: React.ToggleEvent<HTMLDetailsElement>) {
    if (!event.currentTarget.open || songs) return
    setProblem('')
    getSongs().then(setSongs).catch((error: Error) => setProblem(error.message))
  }

  const words = search.toLowerCase()
  const found = (songs ?? []).filter((s) => `${s.title} ${s.artist}`.toLowerCase().includes(words))
  return (
    <details className="library" onToggle={open}>
      <summary>Which songs can it recognise?</summary>
      {problem && <p role="alert">{problem}</p>}
      {songs && (
        <>
          <input
            type="search"
            placeholder={`Search ${songs.length} songs`}
            aria-label="Search songs"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
          <ul>
            {found.slice(0, SHOWN).map((song) => (
              <li key={song.id}>
                {song.source_url ? (
                  <a href={song.source_url} target="_blank" rel="noreferrer">
                    {song.title}
                  </a>
                ) : (
                  song.title
                )}{' '}
                <span>{song.artist}</span>
              </li>
            ))}
          </ul>
          <p className="small">
            Showing {Math.min(SHOWN, found.length)} of {found.length}
          </p>
        </>
      )}
    </details>
  )
}
