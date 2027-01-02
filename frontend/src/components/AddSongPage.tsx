import { useEffect, useState } from 'react'
import { addSong, getJob } from '../api/client'

const MAX_MB = 50

type Status = 'sending' | 'pending' | 'ready' | 'failed'

const MESSAGES: Record<Status, string> = {
  sending: 'Uploading…',
  pending: 'In the queue. The worker is processing it…',
  ready: 'Ready. You can find this song now.',
  failed: 'This file could not be read as music. Try an MP3, WAV, FLAC or OGG file.',
}

export default function AddSongPage() {
  const [title, setTitle] = useState('')
  const [status, setStatus] = useState<Status | null>(null)
  const [added, setAdded] = useState('') // the title shown next to the status
  const [jobId, setJobId] = useState<string | null>(null)
  const [problem, setProblem] = useState('')

  // While a song is being processed, ask the API once a second how it is going
  useEffect(() => {
    if (!jobId) return
    const timer = setInterval(async () => {
      try {
        const { song } = await getJob(jobId)
        if (song === 'pending') return
        setStatus(song)
        setJobId(null) // finished, so stop asking
      } catch {
        // One missed answer doesn't matter: ask again in a second
      }
    }, 1000)
    return () => clearInterval(timer)
  }, [jobId])

  function chooseFile(event: React.ChangeEvent<HTMLInputElement>) {
    const name = event.target.files?.[0]?.name
    if (name && !title) setTitle(name.replace(/\.[^.]+$/, '')) // the file name without ".mp3"
  }

  async function submit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const page = event.currentTarget
    const form = new FormData(page)
    const key = String(form.get('key'))
    form.delete('key') // the key travels in a header, not with the song
    if (!form.get('source_url')) form.delete('source_url')
    setProblem('')
    if ((form.get('file') as File).size > MAX_MB * 1024 * 1024) {
      setProblem(`Songs can be at most ${MAX_MB} MB.`)
      return
    }

    setStatus('sending')
    setAdded(title)
    try {
      const reply = await addSong(form, key)
      setStatus(reply.status)
      setJobId(reply.job_id)
      // Clear only what belongs to this song, so the next one is quick to add
      page.querySelector<HTMLInputElement>('[name=file]')!.value = ''
      setTitle('')
    } catch (error) {
      setStatus(null)
      setProblem((error as Error).message)
    }
  }

  const busy = status === 'sending' || status === 'pending'
  return (
    <main>
      <header>
        <h1>Add a song</h1>
        <p>
          <a href="#">Back to Song Finder</a>
        </p>
      </header>

      <form className="card add-song" onSubmit={submit}>
        <label>
          Admin key
          <input name="key" type="password" autoComplete="current-password" required />
        </label>
        <label>
          Song file
          <input name="file" type="file" accept=".mp3,.wav,.flac,.ogg" onChange={chooseFile} required />
          <small>MP3, WAV, FLAC or OGG, up to {MAX_MB} MB</small>
        </label>
        <label>
          Title
          <input
            name="title"
            maxLength={300}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
          />
        </label>
        <label>
          Artist
          <input name="artist" maxLength={300} required />
        </label>
        <label>
          Licence
          <input name="license" maxLength={300} defaultValue="local testing only" required />
          <small>Keep “local testing only” unless you have the right to use the song online</small>
        </label>
        <label>
          Link to the song (optional)
          <input name="source_url" type="url" pattern="https?://.*" maxLength={500} />
        </label>
        <button disabled={busy}>{busy ? 'Please wait…' : 'Add song'}</button>
      </form>

      <div aria-live="polite">
        {problem && <p className="card problem">{problem}</p>}
        {status && (
          <p className={status === 'failed' ? 'card problem' : 'card'}>
            <strong>{added}</strong>: {MESSAGES[status]}
          </p>
        )}
      </div>
    </main>
  )
}
