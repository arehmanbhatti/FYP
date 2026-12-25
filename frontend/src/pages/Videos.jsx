import { FileVideo, Trash2, Upload as UploadIcon } from 'lucide-react'
import { useRef, useState } from 'react'
import { api } from '../api.js'
import { useData } from '../data.jsx'
import { kindOf, length, nice, progressText, when } from '../format.js'
import { videoLink } from '../route.js'
import { Button, Chip, Dot, Empty, Page } from '../ui.jsx'

function Drop() {
  const { reload, setError } = useData()
  const input = useRef(), [busy, setBusy] = useState(''), [over, setOver] = useState(false)
  const send = async (files) => {
    if (busy) return
    for (const f of files) {
      setBusy(f.name)
      try { await api.upload(f); setError(''); await reload() } catch (e) { setError(`${f.name}: ${e.message}`) }
    }
    setBusy('')
    input.current.value = ''
  }
  return (
    <div onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); send([...e.dataTransfer.files]) }}
      className={`flex flex-wrap items-center justify-between gap-4 rounded-xl border border-dashed p-5 ${over ? 'border-accent bg-accent-soft' : 'border-ink2/40 bg-surface'}`}>
      <input ref={input} type="file" multiple accept="video/*,.mkv,.webm,.avi" className="hidden" onChange={(e) => send([...e.target.files])} data-testid="file" />
      <div><p className="font-medium">{busy ? `Uploading ${busy}…` : 'Drop videos here'}</p>
        <p className="text-sm text-ink2">MP4, WebM, MOV, AVI or MKV, up to 500 MB. The analysis starts by itself, one video at a time.</p></div>
      <Button look="main" disabled={!!busy} onClick={() => input.current.click()}><UploadIcon size={16} />Choose videos</Button>
    </div>
  )
}

function VideoCard({ v }) {
  const { reload, setError } = useData()
  const [broken, setBroken] = useState(false)
  const remove = () => confirm(`Delete "${v.name}" and everything found in it? This cannot be undone.`)
    && api.deleteVideo(v.id).then(reload).catch((e) => setError(e.message))
  const waiting = v.status === 'queued' || v.status === 'running'
  const found = Object.entries(v.summary?.individuals ?? {})
  return (
    <li className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-grid bg-surface">
      <a href={videoLink(v.id)} className="relative block aspect-video overflow-hidden bg-raised" aria-label={`Open ${v.name}`}>
        {v.status === 'done' && !broken
          ? <img src={`/api/videos/${v.id}/poster.jpg`} alt="" loading="lazy" onError={() => setBroken(true)} className="absolute inset-0 size-full object-cover" />
          : <span className="grid size-full place-items-center text-ink2"><FileVideo size={32} strokeWidth={1.25} /></span>}
      </a>
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div><a href={videoLink(v.id)} className="font-medium break-all hover:underline">{v.name}</a>
          <p className="text-sm text-ink2">{when(v.created)}{v.summary && `, ${length(v.summary.seconds)}`}</p></div>
        {waiting && <div><p className="mb-1 text-sm">{progressText(v)}</p>
          <progress className="h-2 w-full accent-(--accent)" value={v.progress} max="1" aria-label="Progress" /></div>}
        {v.status === 'failed' && <p className="text-sm text-bad">Failed: {v.error}</p>}
        <div className="mt-auto flex items-end justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">{found.map(([l, n]) => <Chip key={l}><Dot kind={kindOf(l)} />{nice(l)} {n}</Chip>)}
            {v.status === 'done' && !found.length && <span className="text-sm text-ink2">Nothing found</span>}</div>
          {!waiting && <button type="button" onClick={remove} aria-label={`Delete ${v.name}`} title="Delete" className="rounded-md p-1.5 text-ink2 hover:bg-raised hover:text-bad"><Trash2 size={16} /></button>}
        </div>
      </div>
    </li>
  )
}

export default function Videos() {
  const { videos, loaded } = useData()
  return (
    <Page title="Videos" lead="Upload a recording and open it to see every animal, person and sound in it.">
      <Drop />
      {loaded && !videos.length && <Empty title="No videos yet">Test clips are in the folder data/sample_videos of the project.</Empty>}
      <ul className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{videos.map((v) => <VideoCard key={v.id} v={v} />)}</ul>
    </Page>
  )
}
