import { CircleCheck, CircleDashed, CircleDot, EyeOff } from 'lucide-react'
import { LATER, OBJECTIVES, SPECIES, STACK } from '../content.js'
import model from '../data/model.json'
import { nice } from '../format.js'
import { Card, Page, Table, Td } from '../ui.jsx'

const STATE = { done: [CircleCheck, 'Done', 'text-good'], part: [CircleDot, 'Partly done', 'text-warn'], off: [EyeOff, 'Built, hidden for now', 'text-ink2'], later: [CircleDashed, 'Planned', 'text-ink2'] }
const USED = { as: 'As proposed', changed: 'Changed', open: 'Still open' }

export default function Project() {
  const n = (s) => OBJECTIVES.filter((o) => o[1] === s).length
  return (
    <Page title="AI-Based Biodiversity Monitoring Using Video Analysis" lead="Final Year Design Project 2026–2027. Department of Telecommunications Engineering, NED University of Engineering and Technology.">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="The problem"><p className="text-ink2">In the forests and reserves of Sindh, wildlife is counted by people on site. That takes time, costs a lot and misses what happens at night or far away. Rare animals and intruders often go unnoticed.</p></Card>
        <Card title="Our answer"><p className="text-ink2">A system that watches and listens by itself. It names the animals in a recording, notices people and danger sounds, and keeps a log in which every entry can be checked against the video.</p></Card>
      </div>
      <Card title="Objectives of the proposal" note={`${n('done')} done, ${n('part')} partly done, ${n('off')} built but hidden for now, ${n('later')} planned.`}>
        <ol className="divide-y divide-grid">{OBJECTIVES.map(([title, state, text], i) => { const [Icon, word, cls] = STATE[state]; return (
          <li key={i} className="grid gap-x-6 gap-y-1 py-3.5 first:pt-0 last:pb-0 sm:grid-cols-[1.5rem_1fr_11rem]"><span className="font-mono text-sm text-ink2">{i + 1}</span><div><p className="font-medium">{title}</p><p className="text-sm text-ink2">{text}</p></div>
            <p className={`flex items-start gap-2 text-sm font-medium ${cls}`}><Icon size={17} className="mt-0.5 shrink-0" />{word}</p></li>) })}</ol>
        <p className="mt-4 border-t border-grid pt-4 text-sm"><b className="font-medium">Also still to do:</b> <span className="text-ink2">{LATER.map((x) => x[0].toLowerCase() + x.slice(1)).join('; ')}.</span></p>
      </Card>
      <Card title="Tools, planned and used" flush><Table head={['Part', 'In the proposal', 'Used now', '']}>{STACK.map(([a, b, c, s]) => <tr key={a}><Td className="font-medium">{a}</Td><Td>{b}</Td><Td>{c}</Td><Td className="whitespace-nowrap text-ink2">{USED[s]}</Td></tr>)}</Table></Card>
      <Card title="Sources"><ul className="list-disc space-y-1.5 pl-5 text-sm">
        <li><b className="font-medium">Base paper:</b> Velpula et al. 2026, Multimodal Deep Learning Based Wildlife Intrusion Perception Using YOLOv12 and YAMNet</li>
        <li><b className="font-medium">Animal photos and calls:</b> iNaturalist, research-grade observations with an open licence</li><li><b className="font-medium">Other sounds:</b> ESC-50 (Piczak 2015)</li><li><b className="font-medium">Test clips:</b> Wikimedia Commons</li>
        <li><b className="font-medium">Photos in the species guide:</b> {Object.keys(SPECIES).map((k, i) => { const c = model.credits[k]; return <span key={k}>{i > 0 && '; '}<a className="underline" href={c.url.replace('http:', 'https:')} target="_blank" rel="noreferrer">{nice(k)}</a>, {c.licence === 'cc0' ? 'CC0' : c.credit}</span> })}</li></ul></Card>
    </Page>
  )
}
