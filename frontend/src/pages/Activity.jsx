import { Download } from 'lucide-react'
import { useState } from 'react'
import { useData } from '../data.jsx'
import { clock, kindOf, nice, pct, plural, when } from '../format.js'
import { videoLink } from '../route.js'
import { Button, Card, Empty, field, Label, Page, SOUND_KIND, Table, Td } from '../ui.jsx'

const label = (a) => (a.source === 'sound' ? a.label : nice(a.label))
// a leading = + - @ would run as a formula in Excel
const cell = (x) => { const s = String(x ?? ''); return `"${(/^[=+\-@\t\r]/.test(s) ? `'${s}` : s).replaceAll('"', '""')}"` }

function save(rows) {
  const lines = [['video', 'analysed', 'source', 'type', 'name', 'track', 'from_s', 'to_s', 'confidence'],
    ...rows.map((a) => [a.video, a.created, a.source, a.kind, label(a), a.track_id, a.start_s, a.end_s, a.conf])]
  const url = URL.createObjectURL(new Blob(['\ufeff' + lines.map((r) => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv' }))
  Object.assign(document.createElement('a'), { href: url, download: 'activity_log.csv' }).click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export default function Activity() {
  const { activity, loaded } = useData()
  const [source, setSource] = useState(''), [name, setName] = useState(''), [video, setVideo] = useState('')
  const names = [...new Set(activity.map(label))].sort()
  const videos = [...new Map(activity.map((a) => [a.job_id, a.video]))]
  const rows = activity.filter((a) => (!source || a.source === source) && (!name || label(a) === name) && (!video || a.job_id === video))
  const pick = (text, value, set, options) => <label className="text-sm text-ink2">{text}{' '}<select className={`${field} ml-1 max-w-56 text-ink`} value={value} onChange={(e) => set(e.target.value)}>
    <option value="">All</option>{options.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
  return (
    <Page title="Activity log" lead="Every animal, person and sound of every analysed video in one list. Click a time to see that moment."
      actions={<Button disabled={!rows.length} onClick={() => save(rows)}><Download size={16} />Download list (CSV)</Button>}>
      <div className="flex flex-wrap items-center gap-4">
        {pick('Source', source, setSource, [['video', 'Seen'], ['sound', 'Heard']])}
        {pick('Name', name, setName, names.map((n) => [n, n]))}
        {pick('Video', video, setVideo, videos)}
        <span className="text-sm text-ink2" role="status">{plural(rows.length, 'entry', 'entries')}</span>
      </div>
      <Card flush>
        {rows.length ? <Table head={['Name', 'Source', 'Time in video', 'Best confidence', 'Video', 'Analysed']}>{rows.map((a, i) => <tr key={i}>
          <Td className="font-medium whitespace-nowrap"><Label label={label(a)} kind={a.source === 'sound' ? SOUND_KIND[a.kind][0] : kindOf(a.label)} />{a.track_id != null && <span className="ml-1.5 font-mono text-xs text-ink2">#{a.track_id}</span>}</Td>
          <Td className="whitespace-nowrap">{a.source === 'sound' ? SOUND_KIND[a.kind][1] : 'Seen'}</Td>
          <Td num><a className="underline decoration-ink2/50 underline-offset-2 hover:decoration-ink" href={videoLink(a.job_id, a.start_s)}>{clock(a.start_s)} to {clock(a.end_s)}</a></Td>
          <Td num>{a.conf == null ? '–' : pct(a.conf)}</Td><Td className="break-all">{a.video}</Td><Td className="whitespace-nowrap text-ink2">{when(a.created)}</Td></tr>)}</Table>
          : loaded && <Empty title="No entries">{activity.length ? 'Nothing matches these filters.' : 'Analyse a video first.'}</Empty>}
      </Card>
    </Page>
  )
}
