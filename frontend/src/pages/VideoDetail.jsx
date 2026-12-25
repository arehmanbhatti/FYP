import { ArrowLeft, Download, TriangleAlert } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import AlertTable from '../AlertTable.jsx'
import { useData, useLive } from '../data.jsx'
import { clock, kindOf, length, list, nice, pct, plural, progressText, sureness, upTo, when } from '../format.js'
import { Card, Dot, Empty, field, Hint, kindClass, Label, LinkButton, Meter, Page, SOUND_KIND, Stat, Stats, Sureness, Table, Td } from '../ui.jsx'

function Place({ video }) {
  const { map, reload, setError } = useData()
  const save = (camera_id, recorded) => api.place(video.id, camera_id, recorded || null).then(reload).catch((e) => setError(e.message))
  return (
    <div className="mt-3 flex flex-wrap gap-3 text-sm">
      <label>Camera{' '}<select className={field} value={video.camera_id ?? ''} onChange={(e) => save(e.target.value ? +e.target.value : null, video.recorded)}>
        <option value="">not set</option>{map.cameras.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
      <label>Recorded{' '}<input key={video.recorded} type="datetime-local" className={field} defaultValue={video.recorded ?? ''}
        onBlur={(e) => e.target.value !== (video.recorded ?? '') && save(video.camera_id, e.target.value)} /></label>
    </div>
  )
}

// The result as sentences, so nobody has to read a chart to get the answer.
function InWords({ v }) {
  const per = {}
  for (const t of v.tracks) per[t.label] = (per[t.label] ?? 0) + 1
  const unsure = v.tracks.filter((t) => sureness(t) === 'low')
  const danger = (v.sounds ?? []).filter((s) => s.kind === 'threat'), other = (v.sounds ?? []).filter((s) => s.kind !== 'threat')
  const names = (xs) => list([...new Set(xs.map((s) => s.sound.toLowerCase()))])
  return (
    <div className="space-y-3">
      <p><b className="font-semibold">Seen:</b> {v.tracks.length ? `${upTo(Object.entries(per))}.` : 'no animal and no person.'}</p>
      <p><b className="font-semibold">Heard:</b> {v.sounds == null ? 'the sound was not analysed.' : danger.length ? `possible danger, ${names(danger)}, from ${clock(danger[0].start_s)}.` : 'no danger sound.'}
        {other.length > 0 && ` Also ${names(other)}.`}</p>
      {unsure.length > 0 && <p className="flex gap-2 rounded-lg bg-raised p-3 text-sm"><TriangleAlert size={18} className="mt-0.5 shrink-0 text-warn" />
        <span>The model was unsure about {list(unsure.map((t) => `${nice(t.label)} #${t.track_id}`))}.</span></p>}
      {v.tracks.length > 0 && <p className="text-sm text-ink2">The model can also be wrong when it is sure. Compare each name with its photo below: that is the quickest check.</p>}
    </div>
  )
}

function Timeline({ v, now, onSeek }) {
  const end = Math.max(v.summary?.seconds ?? 0, ...v.tracks.map((t) => t.last_s), ...(v.sounds ?? []).map((s) => s.end_s), 1)
  const step = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600].find((s) => end / s <= 6) ?? 1800
  const ticks = Array.from({ length: Math.floor(end / step) + 1 }, (_, i) => i * step)
  const x = (t) => `${(100 * t) / end}%`
  const bySound = {}
  for (const s of v.sounds ?? []) (bySound[`${s.kind}|${s.sound}`] ??= []).push(s)
  const rows = [
    ...v.tracks.map((t) => ({ key: `t${t.track_id}`, name: `${nice(t.label)} #${t.track_id}`, kind: kindOf(t.label),
      spans: (t.spans ?? [[t.first_s, t.last_s]]).map(([a, b]) => [a, b, `${nice(t.label)} #${t.track_id}, ${clock(a)} to ${clock(b)}`]) })),
    ...Object.entries(bySound).map(([k, xs]) => ({ key: k, name: xs[0].sound, sound: true, kind: SOUND_KIND[xs[0].kind][0],
      spans: xs.map((s) => [s.start_s, s.end_s, `${s.sound}, ${clock(s.start_s)} to ${clock(s.end_s)}, ${pct(s.conf)}`]) })),
  ]
  if (!rows.length) return <p className="text-sm text-ink2">Nothing to show.</p>
  const firstSound = rows.findIndex((r) => r.sound)
  return (
    <div className="overflow-x-auto"><div className="grid min-w-[19rem] grid-cols-[7.5rem_1fr] sm:grid-cols-[10.5rem_1fr] gap-x-3 text-sm">
      {rows.map((r, i) => (
        <div key={r.key} className="contents">
          {(i === 0 || i === firstSound) && <div className={`col-span-2 text-xs text-ink2 ${i ? 'mt-3 border-t border-grid pt-3' : ''} pb-1`}>{r.sound ? 'Heard' : 'Seen'}</div>}
          <div className="flex items-center gap-2 truncate py-1"><Dot kind={r.kind} /><span className="truncate" title={r.name}>{r.name}</span></div>
          <div className="relative my-1 h-5 rounded bg-raised" onClick={(e) => { const b = e.currentTarget.getBoundingClientRect(); onSeek(((e.clientX - b.left) / b.width) * end, true) }}>
            {r.spans.map(([a, b, title]) => <button key={a} type="button" title={title} aria-label={`Play ${title}`} onClick={(e) => { e.stopPropagation(); onSeek(a) }}
              className={`absolute inset-y-0.5 min-w-1.5 rounded-sm hover:opacity-80 ${kindClass(r.kind)}`} style={{ left: x(a), width: x(b - a) }} />)}
            <span aria-hidden className="pointer-events-none absolute -inset-y-1 w-px bg-ink" style={{ left: x(Math.min(now, end)) }} />
          </div>
        </div>))}
      <div /><div className="relative mt-1 h-5 font-mono text-xs text-ink2">{ticks.map((t) => <span key={t} className={`absolute ${t === 0 ? '' : '-translate-x-1/2'}`} style={{ left: x(t) }}>{clock(t).replace('.0 ', ' ')}</span>)}</div>
    </div></div>
  )
}

const spent = (t, state) => (t.behaviour ?? []).filter((b) => b[2] === state).reduce((n, [a, b]) => n + b - a, 0)
const neverMoved = (t) => t.label === 'unknown_animal' && spent(t, 'still') >= 3 && !spent(t, 'moving')

// Moving or staying in place, second by second. Videos analysed before this existed have no data and show nothing.
function Behaviour({ t, onSeek }) {
  const moving = spent(t, 'moving'), still = spent(t, 'still'), size = t.last_s - t.first_s
  if (moving + still < 0.5 || size <= 0) return null
  const x = (s) => `${(100 * (s - t.first_s)) / size}%`
  return (
    <div className="mt-2">
      <p>{[moving > 0 && `Moving for ${clock(moving)}`, still > 0 && `${moving > 0 ? 'in' : 'In'} place for ${clock(still)}`].filter(Boolean).join(', ')}</p>
      <div className="relative mt-1 h-3 rounded-sm bg-raised">{t.behaviour.map(([a, b, s]) => { const title = `${s === 'moving' ? 'Moving' : 'In place'}, ${clock(a)} to ${clock(b)}`
        return <button key={a} type="button" title={title} aria-label={`Play ${title}`} onClick={() => onSeek(a)} style={{ left: x(a), width: x(t.first_s + b - a) }}
          className={`absolute rounded-sm hover:opacity-80 ${kindClass(kindOf(t.label))} ${s === 'moving' ? 'inset-y-0' : 'top-[5px] h-0.5'}`} /> })}</div>
      {neverMoved(t) && <p className="mt-1 text-xs text-ink2">It never moved. It may be an object, such as a stone or a leaf.</p>}
    </div>
  )
}

function Track({ t, jid, onSeek }) {
  const [broken, setBroken] = useState(false)
  return (
    <li className="flex min-w-0 gap-4 rounded-xl border border-grid p-4">
      <div className="grid size-24 shrink-0 place-items-center overflow-hidden rounded-lg bg-raised">
        {broken ? <Dot kind={kindOf(t.label)} /> : <img src={`/api/videos/${jid}/tracks/${t.track_id}.jpg`} alt={`${nice(t.label)} #${t.track_id}, clearest moment`} loading="lazy" onError={() => setBroken(true)} className="size-full object-cover" />}
      </div>
      <div className="min-w-0 flex-1 text-sm">
        <div className="flex flex-wrap items-center justify-between gap-x-3"><span className="text-base font-medium"><Label label={t.label} /> <span className="font-mono text-sm text-ink2">#{t.track_id}</span></span><Sureness level={sureness(t)} /></div>
        <p className="mt-1 text-ink2">In view <button type="button" className="text-ink underline decoration-ink2/50 underline-offset-2 hover:decoration-ink" onClick={() => onSeek(t.first_s)}>{clock(t.first_s)} to {clock(t.last_s)}</button>, {plural(t.hits, 'detection')}</p>
        {t.conf_max != null && <p className="text-ink2">Confidence: best {pct(t.conf_max)}, average {pct(t.conf_mean)}</p>}
        {t.votes?.length > 1 && <div className="mt-2 space-y-1">{t.votes.map((x) => <div key={x.label} className="grid grid-cols-[1fr_5rem_2.5rem] items-center gap-2 text-xs">
          <span className="truncate">{nice(x.label)}</span><Meter value={x.share} label={`${pct(x.share)} of the votes for ${nice(x.label)}`} className={kindClass(kindOf(x.label))} /><span className="text-right font-mono">{pct(x.share)}</span></div>)}</div>}
        {t.votes?.length === 1 && <p className="text-ink2">Every detection gave the same name</p>}
        <Behaviour t={t} onSeek={onSeek} />
      </div>
    </li>
  )
}

export default function VideoDetail({ id, t: startAt }) {
  const { version, videos } = useData(), full = !!useLive()?.full
  const [v, setV] = useState(null), [missing, setMissing] = useState(false), [now, setNow] = useState(0)
  const player = useRef(), box = useRef()
  useEffect(() => { let on = true; api.video(id).then((x) => on && setV(x), () => on && setMissing(true)); return () => { on = false } }, [id, version])
  const go = (t, exact) => {
    const p = player.current
    if (!p) return
    const to = Math.max(0, exact ? t : t - 0.5), set = () => { p.currentTime = to; setNow(to) }
    p.readyState ? set() : p.addEventListener('loadedmetadata', set, { once: true })
    const r = box.current.getBoundingClientRect()
    if (r.top < 0 || r.bottom > innerHeight) box.current.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
  }
  useEffect(() => { if (v?.status === 'done' && startAt != null) go(+startAt) }, [v?.status, startAt])

  const back = <LinkButton href="#/videos"><ArrowLeft size={16} />All videos</LinkButton>
  if (missing) return <Page title="Video not found" lead="It may have been deleted." actions={back} />
  if (!v) return null
  const job = videos.find((x) => x.id === id) ?? v
  if (v.status !== 'done') return (
    <Page title={v.name} lead={`Uploaded ${when(v.created)}`} actions={back}><Card>
      {job.status === 'failed' ? <Empty title="The analysis failed">{job.error}</Empty>
        : <div className="py-4"><p className="mb-2 font-medium">{progressText(job)}</p>
          <progress className="h-2 w-full accent-(--accent)" value={job.progress} max="1" aria-label="Progress" /><p className="mt-2 text-sm text-ink2">The first video after a start can take two minutes longer, because the models are loaded once.</p></div>}
    </Card></Page>)

  return (
    <Page title={v.name} lead={`Analysed ${when(v.created)}`} actions={<>{back}<LinkButton href={`/api/videos/${id}/detections.csv`} download><Download size={16} />Detections (CSV)</LinkButton></>}>
      <Stats className="grid-cols-2 lg:grid-cols-5">
        <Stat label="Length" value={length(v.summary.seconds)} help={`${v.summary.frames.toLocaleString()} frames`} />
        <Stat label="Animal tracks" value={v.tracks.filter((t) => t.kind === 'animal').length} />
        <Stat label="People tracks" value={v.tracks.filter((t) => t.kind === 'person').length} />
        <Stat label="Detections" value={v.summary.detections.toLocaleString()} />
        <Stat label="Sounds noticed" value={v.sounds?.length ?? 0} />
      </Stats>

      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <div ref={box} className="min-w-0">
          <video ref={player} src={`/api/videos/${id}/media`} controls className="max-h-[70vh] w-full rounded-xl bg-black" onTimeUpdate={(e) => setNow(e.target.currentTime)} />
          <p className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink2"><span>Boxes in the video:</span><span className="flex items-center gap-2"><Dot kind="animal" />green, one of the 8 species</span><span className="flex items-center gap-2"><Dot kind="person" />red, person</span><span className="flex items-center gap-2"><Dot kind="unknown" />orange, other animal</span></p>
          {full && <Place video={v} />}
        </div>
        <Card title="In plain words"><InWords v={v} /></Card>
      </div>

      <Card title="Timeline" note="Who was in view and what was heard, second by second. Click anywhere to jump there."><Timeline v={v} now={now} onSeek={go} /></Card>

      <Card title="Everyone in this video" note="One card per track: its clearest moment, how its detections voted on the name, and when it was moving (thick bar) or in place (thin line)."
        right={<Hint label="Model is sure"><b>Sure:</b> at least 80% of the votes and a best confidence of 70%. <b>Unsure:</b> under 60% of the votes, best confidence under 45%, or fewer than 8 detections. This is how sure the model was, not how often it is right.</Hint>}>
        {v.tracks.length ? <ul className="grid gap-4 lg:grid-cols-2">{v.tracks.map((t) => <Track key={t.track_id} t={t} jid={id} onSeek={go} />)}</ul>
          : <Empty title="Nobody was found">No animal or person was seen in at least 5 analysed frames.</Empty>}
      </Card>

      {v.sounds != null && <Card title="Everything that was heard" note="The name is YAMNet's best guess. A danger sound can be real while its exact name is wrong, for example a chainsaw heard as a vehicle." flush>
        {v.sounds.length ? <Table head={['Sound', 'Type', 'Confidence', 'When']}>{v.sounds.map((s, i) => <tr key={i}><Td className="font-medium">{s.sound}</Td>
          <Td><Label label={SOUND_KIND[s.kind][1]} kind={SOUND_KIND[s.kind][0]} /></Td><Td num>{pct(s.conf)}</Td>
          <Td num><button type="button" className="underline decoration-ink2/50 underline-offset-2 hover:decoration-ink" onClick={() => go(s.start_s)}>{clock(s.start_s)} to {clock(s.end_s)}</button></Td></tr>)}</Table>
          : <p className="px-5 pb-5 text-sm text-ink2">No danger, human or animal sound.</p>}
      </Card>}
      {full && <Card title="Alerts"><AlertTable alerts={[...v.alerts].reverse()} onJump={(a) => go(a.video_t)} /></Card>}
    </Page>
  )
}
