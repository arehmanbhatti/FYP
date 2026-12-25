import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api, connect } from './api.js'

const Data = createContext(), LiveState = createContext()
export const useData = () => useContext(Data)
export const useLive = () => useContext(LiveState)

// Everything the pages share. The server's messages keep it current; `version` changes when results changed.
export function DataProvider({ children }) {
  const [s, setS] = useState({ videos: [], stats: null, activity: [], map: { cameras: [], sightings: [] }, loaded: false, version: 0 })
  const [online, setOnline] = useState(true)
  const [error, setError] = useState('')
  const running = useRef(false), again = useRef(false)
  const reload = useCallback(async () => {
    if (running.current) { again.current = true; return }       // one at a time, and once more for what came in between
    running.current = true
    try {
      const [videos, stats, activity, map] = await Promise.all([api.videos(), api.stats(), api.activity(), api.map()])
      setS((o) => ({ videos, stats, activity, map, loaded: true, version: o.version + 1 }))
    } catch (e) { setError(e.message) }
    running.current = false
    if (again.current) { again.current = false; reload() }
  }, [])
  useEffect(() => { reload() }, [reload])
  useEffect(() => connect((m) => {
    if (m.event === 'job') setS((o) => ({ ...o, videos: o.videos.map((v) => (v.id === m.job.id ? m.job : v)) }))
    if (m.event === 'alert' || m.job?.status === 'done' || m.job?.status === 'failed') reload()
  }, (up) => { setOnline(up); if (up) { setError(''); reload() } }), [reload])
  const value = useMemo(() => ({ ...s, online, error, setError, reload }), [s, online, error, reload])
  return <Data.Provider value={value}>{children}</Data.Provider>
}

// Phone camera, asked for once a second. `seen` collects what this phone session has shown so far.
export function LiveProvider({ children }) {
  const [live, setLive] = useState(null)
  const seen = useRef({ session: null, items: new Map() })
  useEffect(() => {
    let timer, stop = false
    const poll = async () => {
      const next = await api.live().catch(() => null)
      if (stop) return
      if (next) {
        const s = seen.current, now = Date.now()
        if (next.session && next.session !== s.session) { s.session = next.session; s.items = new Map() }
        for (const f of next.found ?? []) {
          const old = s.items.get(f.id)
          s.items.set(f.id, { id: f.id, label: f.label, best: Math.max(f.conf, old?.best ?? 0), first: old?.first ?? now, last: now })
        }
        setLive({ ...next, seen: [...s.items.values()].sort((a, b) => b.last - a.last || b.first - a.first) })
      }
      timer = setTimeout(poll, 1000)
    }
    poll()
    return () => { stop = true; clearTimeout(timer) }
  }, [])
  return <LiveState.Provider value={live}>{children}</LiveState.Provider>
}
