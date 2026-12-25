import { Bars, Lines } from '../charts.jsx'
import { LIMITS } from '../content.js'
import model from '../data/model.json'
import { list, nice, pct } from '../format.js'
import { Card, Hint, Meter, Page, Stat, Stats, Table, Td } from '../ui.jsx'

const names = Object.keys(model.species)
const now = model.models.find((m) => m.model === 'v3' && m.conf === model.conf), before = model.models.find((m) => m.model === 'v2' && m.conf === model.conf)
const outOf = (s) => +s.split('/')[1]
const NEG = model.negatives.reduce((n, r) => n + outOf(r.v3), 0)

function Confusion() {
  const { labels, rows } = model.confusion, heads = [...labels.map(nice), 'Missed']
  return (
    <div className="overflow-x-auto"><table className="w-full min-w-[46rem] border-separate border-spacing-0.5 text-sm">
      <thead><tr><th scope="col" className="p-1.5 text-left font-normal text-ink2">Really in the photo</th>{heads.map((h) => <th key={h} scope="col" className="w-[8.5%] p-1 align-bottom text-xs font-medium">{h}</th>)}</tr></thead>
      <tbody>{rows.map((row, i) => { const sum = row.reduce((a, b) => a + b, 0), background = i === labels.length; return (
        <tr key={i}><th scope="row" className="p-1.5 text-left font-medium whitespace-nowrap">{background ? 'No such animal' : nice(labels[i])}</th>
          {row.map((n, j) => { const share = sum ? n / sum : 0; return background && j === labels.length ? <td key={j} />
            : <td key={j} title={`${background ? 'No such animal' : nice(labels[i])}, model said ${heads[j]}: ${n}`} className={`h-9 rounded text-center font-mono text-xs ${i === j ? 'font-medium' : ''} ${n ? '' : 'text-ink2/60'}`}
              style={{ background: background ? 'var(--raised)' : `rgb(var(--heat) / ${0.04 + share * 0.5})` }}>{n}</td> })}</tr>) })}</tbody></table></div>
  )
}

export default function Performance() {
  const rank = [...names].sort((a, b) => model.species[a].recall - model.species[b].recall)
  const sound = model.sound.filter((s) => ['threat', 'human', 'confuser', 'background'].includes(s.sound))
  const SOUND = { threat: ['Danger sounds', 'Chainsaw, engine, saw, horn, helicopter, fireworks', 'raise the alarm, as they should'], human: ['People', 'Footsteps, laughing, coughing, clapping', 'false alarms'],
    confuser: ['Other animals', 'Dogs, cows, roosters, frogs', 'false alarms'], background: ['Nature', 'Wind, rain, thunder, insects, fire', 'false alarms'] }
  return (
    <Page title="Model performance" lead="How good the model is, measured on photos and sounds it had never met in training. Good and bad results are both shown.">
      <Stats className="grid-cols-2 lg:grid-cols-4">
        <Stat label="Right when it gives a name" value={pct(now.precision)} help="Precision, in photos of our 8 species" />
        <Stat label="Animals it finds" value={pct(now.recall)} help="Recall, over all 8 species" />
        <Stat label="Overall score (mAP@50)" value={now.map50.toFixed(2)} help="From 0 to 1, higher is better" />
        <Stat label="False alarms" value={pct(now.false_alarms / NEG)} help={`${now.false_alarms} of ${NEG} photos without our species`} />
      </Stats>

      <Card title="Species by species" note={`Weakest: ${list(rank.slice(0, 2).map((k) => nice(k).toLowerCase()))}, where nearly half are missed. Strongest: ${list(rank.slice(-2).map((k) => nice(k).toLowerCase()))}.`}
        right={<Hint label="Precision and recall"><b>Precision:</b> when the model gives this name, how often it is right, in photos of our species. <b>Recall:</b> of all animals of this species in the photos, how many it finds.</Hint>}>
        <Bars percent max={1} label="Precision and recall per species" labels={rank.toReversed().map(nice)} series={[
          { name: 'Precision', color: '--series2', values: rank.toReversed().map((k) => model.species[k].precision) }, { name: 'Recall', color: '--series', values: rank.toReversed().map((k) => model.species[k].recall) }]} />
      </Card>

      <Card title="What gets mixed up with what" note="Each row is what was really in the photo, each column what the model said. The diagonal is right. Most mistakes are animals that are missed, not animals with a wrong name.">
        <Confusion />
        <p className="mt-3 text-sm text-ink2">Number of animals in the test photos. The last row is the opposite mistake: the model saw a species that was not there.</p>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="The last training" note={`50 rounds over ${model.photos.train.toLocaleString()} pictures, measured after each round on ${model.photos.val} separate ones.`}>
          <Lines percent label="Scores per training round" xTitle="Round" x={model.curve.map((c) => c.epoch)} series={[
            { name: 'Precision', color: '--series2', values: model.curve.map((c) => c.precision) }, { name: 'Recall', color: '--series', values: model.curve.map((c) => c.recall) }, { name: 'mAP@50', color: '--series3', values: model.curve.map((c) => c.map50) }]} />
        </Card>
        <Card title="What it learned from" note="Photos from iNaturalist with an open licence, and everyday pictures from COCO."><Table className="-mx-5" head={['Pictures', 'Number']}>
          {[['Training, total', model.photos.train], ['of which without our species', model.photos.negatives], ['Tuning', model.photos.val], ['Testing', model.photos.test]].map(([k, n]) => <tr key={k}><Td>{k}</Td><Td num>{n.toLocaleString()}</Td></tr>)}</Table>
          <p className="mt-3 text-sm text-ink2">Pictures without our species (look-alikes, people, empty scenes) teach the model when to say nothing. Some training pictures are artificial night copies.</p></Card>
      </div>

      <Card title="How the model got better" note="The first three versions on the same photos, each at its own best setting." flush>
        <Table head={['Version', 'Network', 'mAP@50', 'Precision', 'Recall', 'Recall at night*', 'False alarms']}>{model.history.map((m, i) => <tr key={i}>
          <Td className="font-medium whitespace-nowrap">{['1, first try', '2, more photos', '2, other network'][i]}</Td><Td>{m.model.match(/YOLO\w+/)[0]}</Td><Td num>{m.map50.toFixed(3)}</Td><Td num>{pct(m.precision)}</Td><Td num>{pct(m.recall)}</Td><Td num>{pct(m.night_recall)}</Td><Td num>{m.false_alarms}%</Td></tr>)}</Table>
        <p className="px-5 py-3 text-sm text-ink2">*Artificial night pictures, not real infrared recordings. YOLO12n is the network of our base paper. It raised fewer false alarms but found fewer animals.</p>
      </Card>

      <Card title="Version 3, in use now" note="Trained mainly to stop calling other animals nilgai. It is a trade: better on nilgai and false alarms, a little worse on wild boar and chinkara." flush>
        <Table head={['Measured at the same setting', 'Version 2', 'Version 3']}>
          {[['mAP@50', before.map50.toFixed(3), now.map50.toFixed(3)], [`False alarms (of ${NEG} photos)`, before.false_alarms, now.false_alarms],
            ...['nilgai', 'wild_boar', 'chinkara'].map((k) => [`${nice(k)}, recall`, pct(model.species[k].v2_recall), pct(model.species[k].recall)]),
            ...model.new_photos.filter((r) => r.group === 'look-alikes').map((r) => ['Look-alikes called nilgai', ...[r.v2, r.v3].map((s) => `${s.split(' / ')[0]} of ${s.split(' of ')[1]}`)])].map((r) => <tr key={r[0]}><Td>{r[0]}</Td><Td num>{r[1]}</Td><Td num className="font-medium">{r[2]}</Td></tr>)}</Table>
      </Card>

      <Card title="The danger alarm for sounds" note="Recordings that were not used to set the rule. The first line should be high, the others low.">
        <ul className="space-y-4">{sound.map((s) => <li key={s.sound} className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-[17rem_1fr_13rem] sm:items-center">
          <div><p className="font-medium">{SOUND[s.sound][0]}</p><p className="text-ink2">{SOUND[s.sound][1]}</p></div><Meter value={s.alarm / 100} label={`${s.alarm}%`} className={s.sound === 'threat' ? 'bg-series' : 'bg-series3'} />
          <p><b className="font-semibold">{s.alarm}%</b> <span className="text-ink2">{SOUND[s.sound][2]}, {s.n} recordings</span></p></li>)}</ul>
        <p className="mt-4 text-sm text-ink2">There was no gunshot recording to test with, so nothing can be said about gunshots.</p>
      </Card>

      <Card title="Known limits"><dl className="grid gap-x-8 gap-y-4 text-sm sm:grid-cols-2">{LIMITS.map(([k, v]) => <div key={k}><dt className="font-medium">{k}</dt><dd className="text-ink2">{v}</dd></div>)}</dl></Card>
    </Page>
  )
}
