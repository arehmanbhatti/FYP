async function call(path, options) {
  const r = await fetch(`/api${path}`, options)
  if (!r.ok) {
    const { detail } = await r.json().catch(() => ({}))
    throw new Error(Array.isArray(detail) ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('; ') : detail || `Server error ${r.status}`)
  }
  return r.json()
}

const json = (body) => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  videos: () => call('/videos'),
  video: (id) => call(`/videos/${id}`),
  alerts: (level) => call(`/alerts${level ? `?level=${level}` : ''}`),
  live: () => call('/live'),
  stats: () => call('/stats'),
  seen: (id) => call(`/alerts/${id}/seen`, { method: 'POST' }),
  map: () => call('/map'),
  activity: () => call('/activity'),
  deleteVideo: (id) => call(`/videos/${id}`, { method: 'DELETE' }),
  addCamera: (camera) => call('/cameras', json(camera)),
  deleteCamera: (id) => call(`/cameras/${id}`, { method: 'DELETE' }),
  place: (id, camera_id, recorded) => call(`/videos/${id}/place`, json({ camera_id, recorded })),
  upload: (file) => {
    const body = new FormData()
    body.append('file', file)
    return call('/videos', { method: 'POST', body })
  },
}

// Live messages. Reconnects by itself; onOpen runs on every (re)connect so the page can reload what it missed.
export function connect(onMessage, onState) {
  let ws, timer, closed = false
  const open = () => {
    ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`)
    ws.onopen = () => onState(true)
    ws.onmessage = (e) => onMessage(JSON.parse(e.data))
    ws.onclose = () => {
      if (closed) return
      onState(false)
      timer = setTimeout(open, 2000)
    }
  }
  open()
  return () => { closed = true; clearTimeout(timer); ws.close() }
}
