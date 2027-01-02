export type Sample = {
  file: string
  title: string
  artist: string
  license: string
  licenseUrl: string
  source: string
  stored: boolean
}

const BY = { license: 'CC BY', licenseUrl: 'https://creativecommons.org/licenses/by/3.0/' }
const BY_4 = { license: 'CC BY', licenseUrl: 'https://creativecommons.org/licenses/by/4.0/' }
const BY_SA = { license: 'CC BY-SA', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/' }
const FMA = 'https://freemusicarchive.org/music'

// 5-second excerpts. Only songs whose licence allows sharing a changed copy are used here.
export const SAMPLES: Sample[] = [
  { file: '042372.mp3', title: 'Only Instrumental', artist: 'Broke For Free', ...BY, stored: true,
    source: `${FMA}/Broke_For_Free/Directionless_EP/Broke_For_Free_-_Directionless_EP_-_06_Only_Instrumental` },
  { file: '088848.mp3', title: 'Gravity', artist: 'Josh Woodward', ...BY, stored: true,
    source: `${FMA}/Josh_Woodward/Dirty_Wings/JoshWoodward-DW-04-Gravity` },
  { file: '122082.mp3', title: 'Gonzo', artist: 'Jahzzar', ...BY_SA, stored: true,
    source: `${FMA}/Jahzzar/Message/Gonzo_1906` },
  { file: '052649.mp3', title: 'The Big House', artist: 'Jason Shaw', ...BY, stored: true,
    source: `${FMA}/Jason_Shaw/Audionautix_Tech_Urban_Dance/TU-TheBigHouse` },
  { file: '050952.mp3', title: 'Cattails', artist: 'Kevin MacLeod', ...BY, stored: true,
    source: `${FMA}/Kevin_MacLeod/Contemporary_Sampler/Cattails` },
  { file: '114404.mp3', title: 'Colossal Stillness', artist: 'Scott Holmes', ...BY_4, stored: false,
    source: `${FMA}/Scott_Holmes/Colossal_Stillness/Colossal_Stillness` },
]

export async function loadSample(sample: Sample): Promise<Blob> {
  const res = await fetch(`/samples/${sample.file}`)
  if (!res.ok) throw new Error('This sample could not be loaded.')
  return res.blob()
}
