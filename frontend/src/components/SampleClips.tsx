import { SAMPLES, type Sample } from '../samples'

type Props = { chosen: string | null; onPick: (sample: Sample) => void }

export default function SampleClips({ chosen, onPick }: Props) {
  return (
    <ul className="samples">
      {SAMPLES.map((sample) => (
        <li key={sample.file}>
          <button onClick={() => onPick(sample)} aria-pressed={chosen === sample.file}>
            <strong>{sample.title}</strong>
            <span>{sample.artist}</span>
            {!sample.stored && <em>Not in the library: should say “no match”</em>}
          </button>
        </li>
      ))}
    </ul>
  )
}
