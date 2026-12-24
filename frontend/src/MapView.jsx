import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const nice = (s) => (s || '').replaceAll('_', ' ')
const NOT_SPECIES = ['person', 'unknown_animal']
const PAKISTAN = [[23.6, 60.9], [37.1, 77.8]]

// Consecutive sightings of one species at different cameras. Same or unknown time has no direction, so no arrow.
function moves(sightings) {
  const timed = sightings.filter((s) => s.recorded)
  return timed.slice(1).map((b, i) => [timed[i], b]).filter(([a, b]) => a.camera_id !== b.camera_id && a.recorded < b.recorded)
}

export default function MapView({ data, onChange, onError, onOpen }) {
  const box = useRef(), map = useRef(), layer = useRef(), fitted = useRef('')
  const [species, setSpecies] = useState('')
  const [draft, setDraft] = useState(null)       // {name, lat, lon} of a camera being added
  const { cameras, sightings } = data
  const names = [...new Set(sightings.map((s) => s.label))].filter((l) => !NOT_SPECIES.includes(l)).sort()
  const shown = species ? sightings.filter((s) => s.label === species) : sightings
  const steps = species ? moves(shown) : []
  const cam = Object.fromEntries(cameras.map((c) => [c.id, c]))

  useEffect(() => {
    const m = L.map(box.current).fitBounds(PAKISTAN)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }).addTo(m)
    layer.current = L.layerGroup().addTo(m)
    m.on('click', (e) => {
      const { lat, lng } = e.latlng.wrap()
      setDraft((d) => ({ name: d?.name ?? '', lat: lat.toFixed(5), lon: lng.toFixed(5) }))
    })
    map.current = m
    return () => m.remove()
  }, [])

  useEffect(() => {
    const key = cameras.map((c) => c.id).join()
    if (key && key !== fitted.current) map.current.fitBounds(cameras.map((c) => [c.lat, c.lon]), { padding: [40, 40], maxZoom: 13 })
    fitted.current = key
  }, [cameras])

  useEffect(() => {
    const g = layer.current
    g.clearLayers()
    for (const [a, b] of steps) {
      const from = cam[a.camera_id], to = cam[b.camera_id]
      L.polyline([[from.lat, from.lon], [to.lat, to.lon]], { color: '#f18a59', weight: 3 }).addTo(g)
      const angle = Math.atan2(-(to.lat - from.lat), (to.lon - from.lon) * Math.cos((from.lat * Math.PI) / 180)) * 180 / Math.PI
      L.marker([(from.lat + to.lat) / 2, (from.lon + to.lon) / 2], { interactive: false, icon: L.divIcon({
        className: '', iconSize: [20, 20], html: `<div style="transform:rotate(${angle}deg);color:#b3411a;font-size:18px;line-height:20px;text-align:center">➤</div>` }) }).addTo(g)
    }
    for (const c of cameras) {
      const per = {}
      for (const s of shown) if (s.camera_id === c.id) per[s.label] = (per[s.label] ?? 0) + s.tracks
      const n = Object.values(per).reduce((a, b) => a + b, 0)
      const tip = document.createElement('div')       // textContent, because camera names are free text
      tip.textContent = `${c.name}: ${Object.entries(per).map(([k, v]) => `${nice(k)} ${v}`).join(', ') || 'nothing seen'}`
      L.circleMarker([c.lat, c.lon], { radius: 7 + Math.min(12, 2 * Math.sqrt(n)), color: '#fff', weight: 2,
        fillColor: n ? '#2370cd' : '#777', fillOpacity: 0.9 }).bindTooltip(tip).addTo(g)
    }
    if (draft && draft.lat !== '' && draft.lon !== '' && !isNaN(draft.lat) && !isNaN(draft.lon)) {
      L.circleMarker([+draft.lat, +draft.lon], { radius: 8, color: '#dc3c3d', dashArray: '3', fillOpacity: 0.2 }).addTo(g)
    }
  }, [data, species, draft])

  const add = async (e) => {
    e.preventDefault()
    try { await api.addCamera(draft); setDraft(null); onChange() } catch (err) { onError(err.message) }
  }
  const remove = async (c) => {
    if (!confirm(`Remove camera "${c.name}"? Its videos stay, without a camera.`)) return
    try { await api.deleteCamera(c.id); onChange() } catch (err) { onError(err.message) }
  }
  const field = 'rounded border border-grid bg-surface px-2 py-1'
  const input = (k, label, width) => (
    <label>{label}{' '}<input required aria-label={label} className={`${field} ${width}`} value={draft[k]}
      {...(k === 'name' ? { maxLength: 80 } : { type: 'number', step: 'any' })}
      onChange={(e) => setDraft({ ...draft, [k]: e.target.value })} /></label>
  )
  return (
    <div className="space-y-3 text-sm">
      <label>Species{' '}
        <select className={field} value={species} onChange={(e) => setSpecies(e.target.value)}>
          <option value="">all, no arrows</option>{names.map((n) => <option key={n} value={n}>{nice(n)}</option>)}
        </select></label>
      <div ref={box} className="isolate h-96 w-full rounded" />
      {draft
        ? <form onSubmit={add} className="flex flex-wrap items-center gap-3">
            {input('name', 'Camera name', 'w-40')}{input('lat', 'Latitude', 'w-28')}{input('lon', 'Longitude', 'w-28')}
            <button className="cursor-pointer rounded bg-[#2370cd] px-3 py-1 text-white">Save camera</button>
            <button type="button" className="cursor-pointer underline" onClick={() => setDraft(null)}>Cancel</button>
          </form>
        : <p className="text-ink2">Click the map to add a camera. Set the camera and time of a video in its own view.</p>}
      {species && <div>
        <p className="text-ink2">Arrows follow the recording time. They show where the species was seen next, not that it was the same animal.</p>
        <ol className="mt-1 list-decimal pl-5">{shown.map((s) => <li key={s.job_id}>
          {s.recorded ? new Date(s.recorded).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : 'time not set'}, {cam[s.camera_id]?.name}:{' '}
          <button className="cursor-pointer underline" onClick={() => onOpen(s.job_id)}>{s.video}</button> ({s.tracks} {s.tracks === 1 ? 'track' : 'tracks'})</li>)}</ol>
      </div>}
      {cameras.length > 0 && <ul className="flex flex-wrap gap-x-4 gap-y-1">{cameras.map((c) => <li key={c.id}>{c.name}{' '}
        <button className="cursor-pointer text-xs text-ink2 underline" aria-label={`Remove ${c.name}`} onClick={() => remove(c)}>remove</button></li>)}</ul>}
    </div>
  )
}
