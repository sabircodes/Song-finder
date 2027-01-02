// One name for each of the LEVELS in noise.ts
const NAMES = [
  'No noise',
  'Light noise (+10 dB)',
  'Medium noise (+5 dB)',
  'Noise as strong as the music (0 dB)',
  'Noise stronger than the music (−5 dB)',
  'Mostly noise (−10 dB)',
]

type Props = { value: number; onChange: (value: number) => void }

export default function NoiseSlider({ value, onChange }: Props) {
  return (
    <label className="noise">
      <span>
        Add noise: <strong>{NAMES[value]}</strong>
      </span>
      <input
        type="range"
        min={0}
        max={NAMES.length - 1}
        value={value}
        aria-valuetext={NAMES[value]}
        onChange={(event) => onChange(Number(event.target.value))}
      />
    </label>
  )
}
