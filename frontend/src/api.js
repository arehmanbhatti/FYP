async function call(path, options) {
  const r = await fetch(`/api${path}`, options)
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `Server error ${r.status}`)
  return r.json()
}

export const api = {
  videos: () => call('/videos'),
  video: (id) => call(`/videos/${id}`),
  alerts: (level) => call(`/alerts${level ? `?level=${level}` : ''}`),
  stats: () => call('/stats'),
  seen: (id) => call(`/alerts/${id}/seen`, { method: 'POST' }),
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
