import { useLive } from '../data.jsx'
import { length, pct } from '../format.js'
import LiveView from '../LiveView.jsx'
import { Card, Empty, Label, Page, Table, Td } from '../ui.jsx'

const time = (ms) => new Date(ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })

export default function Live() {
  const live = useLive()
  return (
    <Page title="Live camera" lead="Use a phone as the camera. The phone sends its pictures to this PC over your own WiFi, and the names come back within a moment.">
      <Card>{live ? <LiveView live={live} /> : <p className="text-sm text-ink2">Connecting…</p>}</Card>
      <Card title="Seen in this session" note="Everything the connected phone has shown since it started. It is not saved, and it starts again when the page is reloaded." flush>
        {live?.seen?.length ? <Table head={['Name', 'Track', 'First seen', 'Last seen', 'In view for', 'Best confidence']}>{live.seen.map((s) => <tr key={s.id}>
          <Td className="font-medium"><Label label={s.label} /></Td><Td num>#{s.id}</Td><Td num>{time(s.first)}</Td><Td num>{time(s.last)}</Td><Td num>{length((s.last - s.first) / 1000)}</Td><Td num>{pct(s.best)}</Td></tr>)}</Table>
          : <Empty title="Nothing seen yet">Point the phone at a person, or at an animal video on another screen.</Empty>}
      </Card>
      <Card title="Good to know"><ul className="list-disc space-y-1.5 pl-5 text-sm marker:text-ink2">
        <li>Pictures only: the phone's microphone is not used, so there are no sounds here.</li>
        <li>Frames are analysed and thrown away. Nothing from the phone is stored.</li>
        <li>One phone at a time. The code changes each time the project starts.</li>
        <li>The dashboard itself can only be opened on this PC.</li></ul></Card>
    </Page>
  )
}
