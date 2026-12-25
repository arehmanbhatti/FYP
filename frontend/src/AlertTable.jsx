import { nice, clock, pct, when } from './format.js'
import { Button } from './ui.jsx'

export const LEVELS = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
const BADGE = { CRITICAL: ['▲', 'bg-[#dc3c3d] text-white'], HIGH: ['◆', 'bg-[#f18a59] text-[#0b0b0b]'], MEDIUM: ['●', 'bg-[#fbb315] text-[#0b0b0b]'], LOW: ['○', 'bg-grid text-ink'] }

export default function AlertTable({ alerts, onSeen, onJump, showVideo }) {
  if (!alerts.length) return <p className="text-sm text-ink2">No alerts.</p>
  return (
    <div className="max-h-[36rem] overflow-auto"><table className="w-full text-left text-sm">
      <thead className="sticky top-0 bg-surface text-ink2"><tr>{['Level', 'What', 'Evidence', 'Video time', ...(showVideo ? ['Raised', ''] : [])].map((h, i) => <th key={i} className="py-1 pr-4 font-medium">{h}</th>)}</tr></thead>
      <tbody>{alerts.map((a) => (
        <tr key={a.id} className="border-t border-grid align-top">
          <td className="py-2 pr-4"><span className={`inline-block rounded px-2 py-0.5 text-xs font-semibold whitespace-nowrap ${BADGE[a.level][1]}`}>{BADGE[a.level][0]} {a.level}</span></td>
          <td className="py-2 pr-4"><div className="font-medium">{nice(a.label)}</div><div className="text-xs text-ink2">{a.type.toLowerCase()}{a.track_id != null && `, #${a.track_id}`}{!!a.is_update && ', update'}</div></td>
          <td className="py-2 pr-4">{a.source}<div className="text-xs text-ink2">{nice(a.audio)} {pct(a.conf)}</div></td>
          <td className="py-2 pr-4"><button type="button" className="underline" onClick={() => onJump(a)}>{clock(a.video_t)}</button></td>
          {showVideo && <td className="py-2 pr-4 whitespace-nowrap">{when(a.created)}</td>}
          {showVideo && <td className="py-2">{!a.seen && <Button onClick={() => onSeen(a)}>Mark seen</Button>}</td>}
        </tr>))}</tbody></table></div>
  )
}
