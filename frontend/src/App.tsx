import { useEffect, useState } from 'react'
import { recognize, type Result } from './api/client'
import MatchPlot from './components/MatchPlot'
import NoiseSlider from './components/NoiseSlider'
import Recorder from './components/Recorder'
import ResultCard from './components/ResultCard'
import SampleClips from './components/SampleClips'
import SongList from './components/SongList'
import { addNoise, LEVELS } from './noise'
import { loadSample, SAMPLES, type Sample } from './samples'

type Clip = { audio: Blob; sample: string | null }

export default function App() {
  const [clip, setClip] = useState<Clip | null>(null)
  const [noise, setNoise] = useState(0) // position of the slider, not decibels
  const [sentUrl, setSentUrl] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [searching, setSearching] = useState(false)
  const [problem, setProblem] = useState('')

  function choose(audio: Blob, sample: string | null) {
    setClip({ audio, sample })
    setNoise(0)
    setResult(null)
  }

  async function pickSample(sample: Sample) {
    try {
      choose(await loadSample(sample), sample.file)
    } catch (error) {
      setProblem((error as Error).message)
    }
  }

  // Runs again whenever there is a new clip or the noise changes
  useEffect(() => {
    if (!clip) return
    let current = true // becomes false when a newer search replaces this one
    let url = ''

    async function search(audio: Blob) {
      setSearching(true)
      setProblem('')
      try {
        const noisy = await addNoise(audio, LEVELS[noise])
        if (!current) return
        url = URL.createObjectURL(noisy)
        setSentUrl(url)
        const answer = await recognize(noisy)
        if (current) setResult(answer)
      } catch (error) {
        if (!current) return
        setResult(null)
        setProblem((error as Error).message)
      } finally {
        if (current) setSearching(false)
      }
    }

    // Wait a moment, so dragging the slider sends one request and not five
    const timer = setTimeout(() => search(clip.audio), 400)
    return () => {
      current = false
      clearTimeout(timer)
      if (url) URL.revokeObjectURL(url)
    }
  }, [clip, noise])

  return (
    <main>
      <header>
        <h1>Song Finder</h1>
        <p>Names a song from 5 seconds of sound, and shows you why it matched.</p>
      </header>

      <Recorder onClip={(audio) => choose(audio, null)} onError={setProblem} />
      <p className="hint">
        It only knows the songs in its library, so start with a sample. Chart hits won’t be found.
      </p>

      <h2>Try a sample</h2>
      <SampleClips chosen={clip?.sample ?? null} onPick={pickSample} />

      {clip && (
        <section className="card">
          <NoiseSlider value={noise} onChange={setNoise} />
          {sentUrl && <audio controls src={sentUrl} aria-label="The clip that was sent" />}
        </section>
      )}

      <div aria-live="polite">
        {problem && <p className="card problem">{problem}</p>}
        {searching && !result && <p className="card">Searching…</p>}
        {result && (
          <div className={searching ? 'old' : ''}>
            <ResultCard result={result} />
          </div>
        )}
      </div>
      {result?.song && <MatchPlot match={result} />}

      <SongList />

      <footer className="small">
        <p>Recordings are only used to find the song. They are not kept.</p>
        <p>
          Samples are 5-second excerpts from the Free Music Archive:{' '}
          {SAMPLES.map((sample, i) => (
            <span key={sample.file}>
              {i > 0 && ', '}
              <a href={sample.source}>{sample.title}</a> by {sample.artist} (
              <a href={sample.licenseUrl}>{sample.license}</a>)
            </span>
          ))}
          .
        </p>
        <p>
          <a href="#admin">Add songs (admin only)</a>
        </p>
      </footer>
    </main>
  )
}
