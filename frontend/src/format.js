const NAMES = { person: 'Person', unknown_animal: 'Unknown animal', leopard: 'Leopard', chinkara: 'Chinkara', wild_boar: 'Wild boar',
  striped_hyena: 'Striped hyena', golden_jackal: 'Golden jackal', indian_peafowl: 'Indian peafowl', nilgai: 'Nilgai', mugger: 'Mugger crocodile' }
const MANY = { person: 'people', unknown_animal: 'unknown animals', leopard: 'leopards', wild_boar: 'wild boar', striped_hyena: 'striped hyenas',
  golden_jackal: 'golden jackals', indian_peafowl: 'Indian peafowl', mugger: 'mugger crocodiles' }

export const nice = (s) => NAMES[s] ?? (s || '').replaceAll('_', ' ')
export const count = (n, label) => `${n} ${n === 1 ? (label === 'indian_peafowl' ? nice(label) : nice(label).toLowerCase()) : MANY[label] ?? nice(label).toLowerCase()}`
export const plural = (n, one, many = one + 's') => `${n.toLocaleString()} ${n === 1 ? one : many}`
export const list = (xs) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs.at(-1)}`)
// tracks can count one animal twice, so more than one is "up to"
export const upTo = (per) => (per.some(([, n]) => n > 1) ? 'up to ' : '') + list(per.map(([l, n]) => count(n, l)))
export const pct = (x) => `${Math.round(x * 100)}%`
export const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
// position in a video: 8.2 s, 1:08
export const clock = (t) => (t < 60 ? `${t.toFixed(1)} s` : `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`)
export const length = (t) => (t < 60 ? `${Math.round(t)} s` : t < 3600 ? `${Math.floor(t / 60)} min ${Math.round(t % 60)} s` : `${(t / 3600).toFixed(1)} h`)
export const kindOf = (label) => (label === 'person' ? 'person' : label === 'unknown_animal' ? 'unknown' : 'animal')

// How sure the model was about a track's name. Fixed limits, a reading aid: a sure model can still be wrong.
export function sureness(t) {
  if (t.conf_max == null || t.share == null) return null
  if (t.share < 0.6 || t.conf_max < 0.45 || t.hits < 8) return 'low'
  return t.share >= 0.8 && t.conf_max >= 0.7 ? 'high' : 'medium'
}

export const progressText = (v) => (v.status === 'queued' ? 'Waiting for its turn' : v.progress ? `Analysing, ${pct(v.progress)}` : 'Listening to the sound and getting the models ready…')
