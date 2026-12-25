import { useEffect, useState } from 'react'
import { api } from '../api.js'
import AlertTable, { LEVELS } from '../AlertTable.jsx'
import { useData } from '../data.jsx'
import { videoLink } from '../route.js'
import { Card, field, Page, Stat, Stats } from '../ui.jsx'

export default function Alerts() {
  const { stats, version, reload, setError } = useData()
  const [alerts, setAlerts] = useState([]), [level, setLevel] = useState('')
  useEffect(() => { let on = true; api.alerts(level).then((a) => on && setAlerts(a), (e) => on && setError(e.message)); return () => { on = false } }, [level, version])
  const by = stats?.alerts_by_level ?? {}
  return (
    <Page title="Alerts" lead="Raised once per animal or person, and again only when the level rises.">
      <Stats className="grid-cols-2 lg:grid-cols-5"><Stat label="Not seen yet" value={stats?.unseen ?? 0} />{LEVELS.map((l) => <Stat key={l} label={l[0] + l.slice(1).toLowerCase()} value={by[l] ?? 0} />)}</Stats>
      <Card title="All alerts" right={<select aria-label="Alert level" value={level} onChange={(e) => setLevel(e.target.value)} className={field}><option value="">All levels</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}</select>}>
        <AlertTable alerts={alerts} showVideo onJump={(a) => { location.hash = videoLink(a.job_id, a.video_t) }} onSeen={(a) => api.seen(a.id).then(reload).catch((e) => setError(e.message))} />
      </Card>
    </Page>
  )
}
