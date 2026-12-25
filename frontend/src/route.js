import { useSyncExternalStore } from 'react'

// #/videos/abc?t=12  ->  { page: 'videos', id: 'abc', query: { t: '12' } }
const subscribe = (f) => { addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }
export function useRoute() {
  const hash = useSyncExternalStore(subscribe, () => location.hash)
  const [path, query = ''] = hash.replace(/^#\/?/, '').split('?')
  const [page = '', id] = path.split('/')
  return { page: page || 'overview', id, query: Object.fromEntries(new URLSearchParams(query)) }
}
export const videoLink = (id, t) => `#/videos/${id}${t != null ? `?t=${t}` : ''}`
