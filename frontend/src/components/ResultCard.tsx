import type { Result } from '../api/client'

function clock(seconds: number) {
  const whole = Math.max(0, Math.round(seconds))
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`
}

export default function ResultCard({ result }: { result: Result }) {
  if (result.song === null) {
    return (
      <div className="card">
        <h2>No match</h2>
        <p>
          The closest song got {result.score} {result.score === 1 ? 'vote' : 'votes'}, and{' '}
          {result.votes_needed} are needed. Either the song is not in the library, or the clip is too
          noisy.
        </p>
      </div>
    )
  }
  const { song, score, position_seconds, votes_needed } = result
  return (
    <div className="card">
      <h2>{song.title}</h2>
      <p className="artist">{song.artist}</p>
      <p>
        {score} votes ({votes_needed} needed). Your clip starts at about {clock(position_seconds)} in
        the song.
      </p>
      <p className="small">
        Licence: {song.license}
        {song.source_url && (
          <>
            {' · '}
            <a href={song.source_url} target="_blank" rel="noreferrer">
              Source
            </a>
          </>
        )}
      </p>
    </div>
  )
}
