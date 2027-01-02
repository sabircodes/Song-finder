import { useState } from 'react'
import type { Match, Point } from '../api/client'

// The drawing is 480 by 300 units and stretches to fit the page
const WIDTH = 480
const HEIGHT = 300
const LEFT = 48
const RIGHT = WIDTH - 12
const TOP = 12
const BOTTOM = HEIGHT - 40
const SECONDS_AROUND = 8 // how much of the song to show before and after the clip

/** Several fingerprints often start at the same point. Draw it only once. */
function unique(points: Point[]) {
  return [...new Map(points.map((point) => [point.join(), point])).values()]
}

function ticks(from: number, to: number, step: number) {
  const list = []
  for (let value = Math.ceil(from / step) * step; value <= to; value += step) list.push(value)
  return list
}

export default function MatchPlot({ match }: { match: Match }) {
  const [near, setNear] = useState<Point | null>(null)

  const start = match.position_seconds
  const everyPoint = [...match.matching_points, ...match.other_points]
  const clipEnd = Math.max(1, Math.ceil(Math.max(...everyPoint.map(([clip]) => clip))))
  const low = Math.max(0, start - SECONDS_AROUND)
  const high = start + clipEnd + SECONDS_AROUND

  const x = (clip: number) => LEFT + (clip / clipEnd) * (RIGHT - LEFT)
  const y = (song: number) => BOTTOM - ((song - low) / (high - low)) * (BOTTOM - TOP)

  const agree = unique(match.matching_points)
  const other = unique(match.other_points).filter(([, song]) => song >= low && song <= high)

  function findNearest(event: React.PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect()
    const px = ((event.clientX - box.left) / box.width) * WIDTH
    const py = ((event.clientY - box.top) / box.height) * HEIGHT
    const distance = ([clip, song]: Point) => Math.hypot(x(clip) - px, y(song) - py)
    const best = [...agree, ...other].reduce((a, b) => (distance(b) < distance(a) ? b : a))
    setNear(distance(best) < 20 ? best : null)
  }

  return (
    <figure className="card plot">
      <figcaption>
        <h3>Why this matched</h3>
        <p>
          Each dot is a sound pattern found in both your clip and the song. In the right song, the
          dots line up, because both play forward together. {match.score} patterns agree on the same
          place. {match.other_points.length} point somewhere else in the song.
        </p>
        <ul className="legend">
          <li className="agree">Agrees: counts as a vote</li>
          <li className="other">Points somewhere else</li>
        </ul>
      </figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`${match.score} matching points form a straight line starting ${start} seconds into the song`}
        onPointerMove={findNearest}
        onPointerLeave={() => setNear(null)}
      >
        {ticks(low, high, 5).map((song) => (
          <g key={song}>
            <line className="grid" x1={LEFT} x2={RIGHT} y1={y(song)} y2={y(song)} />
            <text x={LEFT - 6} y={y(song) + 4} textAnchor="end">
              {song}
            </text>
          </g>
        ))}
        {ticks(0, clipEnd, clipEnd > 8 ? 2 : 1).map((clip) => (
          <text key={clip} x={x(clip)} y={BOTTOM + 16} textAnchor="middle">
            {clip}
          </text>
        ))}
        <line className="axis" x1={LEFT} x2={RIGHT} y1={BOTTOM} y2={BOTTOM} />
        <text x={(LEFT + RIGHT) / 2} y={HEIGHT - 6} textAnchor="middle">
          Seconds into your clip
        </text>
        <text transform={`translate(12 ${(TOP + BOTTOM) / 2}) rotate(-90)`} textAnchor="middle">
          Seconds into the song
        </text>
        {other.map(([clip, song]) => (
          <circle key={`${clip},${song}`} className="other" cx={x(clip)} cy={y(song)} r={2.5} />
        ))}
        {agree.map(([clip, song]) => (
          <circle key={`${clip},${song}`} className="agree" cx={x(clip)} cy={y(song)} r={4} />
        ))}
        {near && <circle className="near" cx={x(near[0])} cy={y(near[1])} r={7} />}
      </svg>
      <p className="small">
        {near
          ? `${near[0].toFixed(2)} s in your clip matches ${near[1].toFixed(2)} s in the song`
          : 'Point at a dot to see its times.'}
      </p>
    </figure>
  )
}
