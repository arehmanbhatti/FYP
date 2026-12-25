import { ArrowRight, Smartphone, Upload as UploadIcon } from 'lucide-react'
import { useState } from 'react'
import { Bars } from '../charts.jsx'
import { STEPS } from '../content.js'
import { useData, useLive } from '../data.jsx'
import { clock, kindOf, length, nice, upTo, when } from '../format.js'
import { videoLink } from '../route.js'
import { Card, Chip, Dot, Empty, LinkButton, SOUND_KIND, Stat, Stats } from '../ui.jsx'

function Latest({ video }) {
  const [broken, setBroken] = useState(false)
  const found = Object.entries(video.summary?.individuals ?? {})
  return (
    <a href={videoLink(video.id)} className="group block overflow-hidden rounded-xl border border-grid bg-surface">
      {!broken && <img src={`/api/videos/${video.id}/poster.jpg`} alt="" onError={() => setBroken(true)} className="aspect-video w-full object-cover" />}
      <div className="p-4">
        <p className="text-sm text-ink2">Latest result, {when(video.created)}</p>
        <p className="mt-0.5 font-medium">{found.length ? `Found ${upTo(found)}` : 'No animal or person found'}</p>
        <p className="mt-1 inline-flex items-center gap-1 text-sm text-accent group-hover:underline">Open {video.name} <ArrowRight size={14} /></p>
      </div>
    </a>
  )
}

function Status() {
  const { online, stats } = useData(), live = useLive()
  const busy = (stats?.videos.running ?? 0) + (stats?.videos.queued ?? 0)
  const rows = [
    ['Server', online ? 'Connected' : 'Not reachable', online],
    ['Video analysis', busy ? `${busy} in progress` : 'Ready', online],
    ['Live model', !live?.phone ? 'Off' : live.error ? 'Did not load' : live.ready ? 'Loaded' : 'Loading…', !!live?.ready],
    ['Phone camera', live?.active ? 'Sending pictures' : 'Not connected', !!live?.active],
  ]
  return <dl className="divide-y divide-grid text-sm">{rows.map(([k, v, ok]) => <div key={k} className="flex justify-between gap-4 py-2.5 first:pt-0 last:pb-0">
    <dt>{k}</dt><dd className="flex items-center gap-2 text-ink2"><span aria-hidden className={`size-2 rounded-full ${ok ? 'bg-animal' : 'bg-grid'}`} />{v}</dd></div>)}</dl>
}

export default function Overview() {
  const { videos, stats, activity, loaded } = useData()
  const latest = videos.find((v) => v.status === 'done')
  const per = Object.entries(stats?.individuals_by_label ?? {}).sort((a, b) => b[1] - a[1])
  const people = stats?.individuals_by_label.person ?? 0
  const all = per.reduce((n, [, v]) => n + v, 0)
  const t = stats?.totals
  return (
    <div className="space-y-6">
      <div className="grid items-center gap-8 lg:grid-cols-[1.35fr_1fr]">
        <div>
          <h1 className="max-w-xl text-[2.1rem] leading-[1.12] font-semibold tracking-tight sm:text-[2.6rem]">Which animals are here, and who else is?</h1>
          <p className="mt-4 max-w-xl text-ink2">Give this system a video or a phone camera. It finds and names 8 wild species of Pakistan, notices people, follows each one through the video and listens for danger sounds such as a chainsaw.</p>
          <div className="mt-6 flex flex-wrap gap-2">
            <LinkButton look="main" href="#/videos"><UploadIcon size={16} />Analyse a video</LinkButton>
            <LinkButton href="#/live"><Smartphone size={16} />Use a phone camera</LinkButton>
          </div>
        </div>
        {latest && <Latest key={latest.id} video={latest} />}
      </div>

      {loaded && <Stats className="grid-cols-2 lg:grid-cols-5">
        <Stat label="Videos analysed" value={stats.videos.done ?? 0} help={`${length(t.seconds)} of footage`} />
        <Stat label="Animal tracks" value={all - people} help="Highest possible number of animals" />
        <Stat label="People tracks" value={people} help="Highest possible number of people" />
        <Stat label="Detections" value={t.detections.toLocaleString()} help={`Boxes drawn in ${t.frames.toLocaleString()} frames`} />
        <Stat label="Sounds noticed" value={t.audio_events} help="Danger, human and animal sounds" />
      </Stats>}

      <div className="grid gap-6 lg:grid-cols-[1.35fr_1fr]">
        <div className="grid min-w-0 content-start gap-6">
          <Card title="What was found" note="Tracks per species, over all videos">
            {per.length ? <Bars label="Tracks per species" labels={per.map(([l]) => nice(l))} series={[{ name: 'Tracks', color: '--series', values: per.map(([, n]) => n) }]} />
              : <Empty title="Nothing yet">Analyse a video and its animals appear here.</Empty>}
          </Card>
          <Card title="System status"><Status /></Card>
        </div>
        <Card title="Latest activity" right={<a href="#/activity" className="text-sm text-accent hover:underline">Full log</a>}>
            {!activity.length && <p className="text-sm text-ink2">Nothing recorded yet.</p>}
            <ul className="divide-y divide-grid text-sm">{activity.slice(0, 10).map((a, i) => {
              const kind = a.source === 'sound' ? SOUND_KIND[a.kind][0] : kindOf(a.label)
              return <li key={i} className="py-2.5 first:pt-0 last:pb-0"><a href={videoLink(a.job_id, a.start_s)} className="flex items-baseline gap-2 hover:underline">
                <Dot kind={kind} /><span className="min-w-0 flex-1 truncate">{a.source === 'sound' ? `Heard: ${a.label}` : `Seen: ${nice(a.label)}`}</span>
                <span className="font-mono text-xs text-ink2">{clock(a.start_s)}</span></a></li>
            })}</ul>
        </Card>
      </div>

      <Card title="From video to answer" note="Six steps, the same for every video" right={<a href="#/how" className="text-sm text-accent hover:underline">Explained in detail</a>}>
        <ol className="grid gap-x-6 gap-y-5 sm:grid-cols-2 lg:grid-cols-3">{STEPS.map((s, i) => (
          <li key={s.id} className="flex gap-3"><span className="font-mono text-sm text-accent">{i + 1}</span>
            <div><p className="font-medium">{s.title}</p><p className="text-sm text-ink2">{s.short}</p><p className="mt-1.5"><Chip>{s.tool}</Chip></p></div></li>))}</ol>
      </Card>
    </div>
  )
}
