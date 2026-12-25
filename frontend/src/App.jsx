import { useCallback, useEffect, useRef, useState } from 'react'
import { api, connect } from './api.js'
import BarChart from './BarChart.jsx'
import LiveView from './LiveView.jsx'
import MapView from './MapView.jsx'

const LEVELS = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
const BADGE = {
  CRITICAL: ['▲', 'bg-[#dc3c3d] text-white'],
  HIGH: ['◆', 'bg-[#f18a59] text-[#0b0b0b]'],
  MEDIUM: ['●', 'bg-[#fbb315] text-[#0b0b0b]'],
  LOW: ['○', 'bg-grid text-ink'],
}
const SOUND = { threat: '▲ danger sound', human: 'human sound', animal: 'animal sound' }
const nice = (s) => (s || '').replaceAll('_', ' ')
const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })

function Badge({ level }) {
  const [icon, cls] = BADGE[level]
  return <span className={`inline-block whitespace-nowrap rounded px-2 py-0.5 text-xs font-semibold ${cls}`}>{icon} {level}</span>
}

function Card({ title, right, children }) {
  return (
    <section className="min-w-0 rounded-lg border border-grid bg-surface p-4">
      <div className="mb-3 flex items-center justify-between gap-2"><h2 className="font-semibold">{title}</h2>{right}</div>
      {children}
    </section>
  )
}

function Tile({ label, value }) {
  return (
    <div className="rounded-lg border border-grid bg-surface p-4">
      <div className="text-sm text-ink2">{label}</div>
      <div className="text-3xl font-semibold">{value}</div>
    </div>
  )
}

function Upload({ onDone, onError }) {
  const input = useRef()
  const [busy, setBusy] = useState(false)
  const send = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setBusy(true)
    try { onDone(await api.upload(file)) } catch (err) { onError(err.message) }
    setBusy(false)
    input.current.value = ''
  }
  return (
    <>
      <input ref={input} type="file" accept="video/*,.mkv,.webm,.avi" className="hidden" onChange={send} data-testid="file" />
      <button disabled={busy} onClick={() => input.current.click()}
        className="cursor-pointer rounded bg-[#2370cd] px-4 py-2 font-medium text-white disabled:opacity-60">
        {busy ? 'Uploading…' : 'Upload video'}
      </button>
    </>
  )
}

function AlertTable({ alerts, onSeen, onJump, showVideo }) {
  if (!alerts.length) return <p className="text-sm text-ink2">No alerts.</p>
  return (
    <div className="max-h-[28rem] overflow-auto">
      <table className="w-full text-left text-sm">
        <thead className="sticky top-0 bg-surface text-ink2">
          <tr>{['Level', 'What', 'Evidence', 'Video time', ...(showVideo ? ['Raised', ''] : [])].map((h, i) =>
            <th key={i} className="py-1 pr-3 font-medium">{h}</th>)}</tr>
        </thead>
        <tbody>
          {alerts.map((a) => (
            <tr key={a.id} className="border-t border-grid align-top">
              <td className="py-2 pr-3"><Badge level={a.level} /></td>
              <td className="py-2 pr-3">
                <div className="font-medium">{nice(a.label)}</div>
                <div className="text-xs text-ink2">{a.type.toLowerCase()}{a.track_id != null && ` · #${a.track_id}`}{!!a.is_update && ' · update'}</div>
              </td>
              <td className="py-2 pr-3">{a.source}<div className="text-xs text-ink2">{nice(a.audio)} {(a.conf * 100).toFixed(0)}%</div></td>
              <td className="py-2 pr-3">
                <button className="cursor-pointer underline" onClick={() => onJump(a)}>{a.video_t.toFixed(1)} s</button>
              </td>
              {showVideo && <td className="py-2 pr-3 whitespace-nowrap">{when(a.created)}</td>}
              {showVideo && <td className="py-2">{!a.seen &&
                <button className="cursor-pointer rounded border border-grid px-2 py-0.5 text-xs" onClick={() => onSeen(a)}>Mark seen</button>}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Place({ video, cameras, onSaved, onError }) {
  const save = (camera_id, recorded) => api.place(video.id, camera_id, recorded || null).then(onSaved).catch((e) => onError(e.message))
  const field = 'rounded border border-grid bg-surface px-2 py-1'
  return (
    <div className="mt-3 flex flex-wrap gap-3 text-sm">
      <label>Camera{' '}
        <select className={field} value={video.camera_id ?? ''} onChange={(e) => save(e.target.value ? +e.target.value : null, video.recorded)}>
          <option value="">not set</option>{cameras.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select></label>
      <label>Recorded{' '}
        <input key={video.recorded} type="datetime-local" className={field} defaultValue={video.recorded ?? ''}
          onBlur={(e) => e.target.value !== (video.recorded ?? '') && save(video.camera_id, e.target.value)} /></label>
    </div>
  )
}

function VideoView({ id, seek, onClose, version, cameras, onSaved, onError, full }) {
  const [v, setV] = useState(null)
  const player = useRef()
  useEffect(() => { api.video(id).then(setV).catch(() => setV(null)) }, [id, version])
  const go = (t) => {
    const p = player.current
    if (!p) return
    const set = () => { p.currentTime = Math.max(0, t - 1) }
    p.readyState ? set() : p.addEventListener('loadedmetadata', set, { once: true })
  }
  useEffect(() => { if (v?.status === 'done' && seek != null) go(seek.t) }, [v?.status, seek])
  if (!v) return null
  return (
    <Card title={v.name} right={<button className="cursor-pointer text-sm underline" onClick={onClose}>Close</button>}>
      <div className="grid gap-4 lg:grid-cols-2 [&>*]:min-w-0">
        <div>
          {v.status === 'done'
            ? <video ref={player} src={`/api/videos/${id}/media`} controls className="w-full rounded" />
            : <p className="text-sm text-ink2">{v.status === 'failed' ? `Failed: ${v.error}` : `Analysing… ${Math.round(v.progress * 100)}%`}</p>}
          {full && <Place video={v} cameras={cameras} onSaved={onSaved} onError={onError} />}
        </div>
        <div>
          {full && <AlertTable alerts={[...v.alerts].reverse()} onJump={(a) => go(a.video_t)} />}
          {full && v.tracks.length > 0 && <p className="mt-3 text-sm text-ink2">
            Tracks (upper limit for the number of individuals): {v.tracks.map((t) => `${nice(t.label)} #${t.track_id}`).join(', ')}</p>}
          {!full && v.status === 'done' && <>
            <h3 className="mb-1 text-sm font-medium">Seen in this video</h3>
            {!v.tracks.length && <p className="text-sm text-ink2">Nothing detected.</p>}
            <ul className="divide-y divide-grid text-sm">{v.tracks.map((t, i) => <li key={i} className="py-2">
              {nice(t.label)}{' '}<button className="cursor-pointer text-ink2 underline" onClick={() => go(t.first_s)}>{t.first_s.toFixed(1)} to {t.last_s.toFixed(1)} s</button></li>)}</ul>
          </>}
          {v.status === 'done' && v.sounds && <>
            <h3 className="mt-4 mb-1 text-sm font-medium">Heard in this video</h3>
            {!v.sounds.length && <p className="text-sm text-ink2">No danger, human or animal sound.</p>}
            <ul className="divide-y divide-grid text-sm">{v.sounds.map((s, i) => <li key={i} className="flex flex-wrap items-center gap-2 py-2">
              <span className="font-medium">{s.sound}</span>
              <span className={`rounded px-2 py-0.5 text-xs font-semibold ${s.kind === 'threat' ? 'bg-[#dc3c3d] text-white' : 'bg-grid text-ink'}`}>{SOUND[s.kind]}</span>
              <span className="text-ink2">{Math.round(s.conf * 100)}%</span>
              <button className="cursor-pointer text-ink2 underline" onClick={() => go(s.start_s)}>{s.start_s.toFixed(1)} to {s.end_s.toFixed(1)} s</button></li>)}</ul>
          </>}
        </div>
      </div>
    </Card>
  )
}

export default function App() {
  const [videos, setVideos] = useState([])
  const [alerts, setAlerts] = useState([])
  const [stats, setStats] = useState(null)
  const [map, setMap] = useState({ cameras: [], sightings: [] })
  const [level, setLevel] = useState('')
  const [open, setOpen] = useState(null)       // {id, seek}
  const [online, setOnline] = useState(true)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)
  const [live, setLive] = useState(null)
  const full = !!live?.full
  const levelRef = useRef(level)
  levelRef.current = level

  const reload = useCallback(async () => {
    try {
      const [v, a, s, m] = await Promise.all([api.videos(), api.alerts(levelRef.current), api.stats(), api.map()])
      setVideos(v); setAlerts(a); setStats(s); setMap(m); setVersion((n) => n + 1)
    } catch (e) { setError(e.message) }
  }, [])

  useEffect(() => { reload() }, [level, reload])
  useEffect(() => connect((m) => {
    if (m.event === 'job') setVideos((vs) => vs.map((v) => (v.id === m.job.id ? m.job : v)))
    if (m.event === 'alert' || m.job?.status === 'done' || m.job?.status === 'failed') reload()
  }, (up) => { setOnline(up); if (up) reload() }), [reload])

  useEffect(() => {
    let timer, stop = false
    const poll = async () => {
      const next = await api.live().catch(() => null)
      if (stop) return
      if (next) setLive(next)
      timer = setTimeout(poll, 1000)
    }
    poll()
    return () => { stop = true; clearTimeout(timer) }
  }, [])

  const jump = (a) => setOpen({ id: a.job_id, seek: { t: a.video_t } })
  const seen = (a) => api.seen(a.id).then(reload).catch((e) => setError(e.message))
  const byLevel = stats?.alerts_by_level ?? {}
  const labels = Object.entries(stats?.individuals_by_label ?? {}).map(([k, n]) => [nice(k), n]).sort((a, b) => b[1] - a[1])

  return (
    <main className="mx-auto max-w-7xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Biodiversity Monitor</h1>
          <p className="text-sm text-ink2">{online ? '● Live' : '○ Server not reachable, trying again…'}</p>
        </div>
        <Upload onDone={(j) => { setError(''); setVideos((v) => [j, ...v.filter((x) => x.id !== j.id)]); reload() }} onError={setError} />
      </header>
      {error && <p role="alert" className="rounded border border-[#dc3c3d] p-2 text-sm">{error}{' '}
        <button className="cursor-pointer underline" onClick={() => setError('')}>Dismiss</button></p>}

      {live && <Card title="Live phone camera"><LiveView live={live} /></Card>}

      {full && <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Tile label="Videos analysed" value={stats?.videos.done ?? 0} />
        <Tile label="Alerts not seen" value={stats?.unseen ?? 0} />
        <Tile label="Critical alerts" value={byLevel.CRITICAL ?? 0} />
        <Tile label="High alerts" value={byLevel.HIGH ?? 0} />
      </div>}

      {open && <VideoView id={open.id} seek={open.seek} version={version} onClose={() => setOpen(null)}
        cameras={map.cameras} onSaved={reload} onError={setError} full={full} />}

      <div className={full ? 'grid gap-4 lg:grid-cols-3' : ''}>
        {full && <div className="min-w-0 space-y-4 lg:col-span-2">
          <Card title="Alerts" right={
            <select aria-label="Alert level" value={level} onChange={(e) => setLevel(e.target.value)} className="rounded border border-grid bg-surface px-2 py-1 text-sm">
              <option value="">All levels</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}
            </select>}>
            <AlertTable alerts={alerts} onSeen={seen} onJump={jump} showVideo />
          </Card>
          <Card title="Camera map">
            <MapView data={map} onChange={reload} onError={setError} onOpen={(id) => setOpen({ id, seek: null })} />
          </Card>
        </div>}
        <div className={full ? 'min-w-0 space-y-4' : 'grid gap-4 md:grid-cols-2'}>
          <Card title="Tracks per species">
            {labels.length ? <BarChart rows={labels} label="Tracks per species" /> : <p className="text-sm text-ink2">No data yet.</p>}
          </Card>
          <Card title="Videos">
            {!videos.length && <p className="text-sm text-ink2">Upload a video to start.</p>}
            <ul className="divide-y divide-grid text-sm">
              {videos.map((v) => (
                <li key={v.id} className="py-2">
                  <button className="cursor-pointer font-medium underline" onClick={() => setOpen({ id: v.id, seek: null })}>{v.name}</button>
                  <div className="text-xs text-ink2">{when(v.created)} · {v.status === 'running' ? `analysing ${Math.round(v.progress * 100)}%` : v.status}</div>
                  {v.status === 'running' && <progress className="h-1.5 w-full" value={v.progress} max="1" />}
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </main>
  )
}
