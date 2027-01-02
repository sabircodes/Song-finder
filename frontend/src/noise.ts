// Adds white noise to a clip inside the browser, the same way tests/accuracy.py does.

const SAMPLE_RATE = 11025 // the rate the engine uses, so "+5 dB" means the same as in the accuracy test

/** How much louder the music is than the noise, in decibels: the levels in the README's accuracy test. */
export const LEVELS = [null, 10, 5, 0, -5, -10]

/** Decode any audio the browser can play into one channel at SAMPLE_RATE. */
async function decode(clip: Blob): Promise<Float32Array> {
  const context = new OfflineAudioContext(1, 1, SAMPLE_RATE)
  const audio = await context.decodeAudioData(await clip.arrayBuffer())
  const mono = new Float32Array(audio.length)
  for (let channel = 0; channel < audio.numberOfChannels; channel++) {
    audio.getChannelData(channel).forEach((value, i) => {
      mono[i] += value / audio.numberOfChannels
    })
  }
  return mono
}

/** A random number that is usually near 0 (a bell curve), which is what white noise is made of. */
function randomNormal() {
  return Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random())
}

/** Put samples into a WAV file: a 44-byte header, then one 16-bit number per sample. */
function toWav(samples: Float32Array): Blob {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2))
  const text = (at: number, value: string) =>
    [...value].forEach((letter, i) => view.setUint8(at + i, letter.charCodeAt(0)))
  text(0, 'RIFF')
  view.setUint32(4, 36 + samples.length * 2, true)
  text(8, 'WAVEfmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true) // plain, uncompressed audio
  view.setUint16(22, 1, true) // one channel
  view.setUint32(24, SAMPLE_RATE, true)
  view.setUint32(28, SAMPLE_RATE * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  text(36, 'data')
  view.setUint32(40, samples.length * 2, true)

  // Loud noise can go past the highest value a WAV can hold, so turn everything down together
  const loudest = samples.reduce((max, value) => Math.max(max, Math.abs(value)), 1)
  samples.forEach((value, i) => view.setInt16(44 + i * 2, (value / loudest) * 32767, true))
  return new Blob([view], { type: 'audio/wav' })
}

/** level = how much louder the music is than the noise, in decibels. null means no noise. */
export async function addNoise(clip: Blob, level: number | null): Promise<Blob> {
  if (level === null) return clip
  const music = await decode(clip)
  const loudness = Math.sqrt(music.reduce((sum, value) => sum + value * value, 0) / music.length)
  const noise = loudness / 10 ** (level / 20)
  return toWav(music.map((value) => value + noise * randomNormal()))
}
