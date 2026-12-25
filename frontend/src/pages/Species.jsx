import { ArrowLeft, Volume2 } from 'lucide-react'
import { SOUND_SPECIES, SPECIES } from '../content.js'
import { useData } from '../data.jsx'
import model from '../data/model.json'
import { clock, nice, pct, plural } from '../format.js'
import { videoLink } from '../route.js'
import { Card, Chip, Empty, LinkButton, Meter, Page, Table, Td } from '../ui.jsx'

const Score = ({ k, value }) => <div className="grid grid-cols-[4.5rem_1fr_2.5rem] items-center gap-2 text-sm"><span className="text-ink2">{k}</span><Meter value={value} label={`${k} ${pct(value)}`} /><span className="text-right font-mono text-xs">{pct(value)}</span></div>
const sightings = (activity, key) => activity.filter((a) => a.source === 'video' && a.label === key)

function One({ id }) {
  const { activity } = useData(), s = SPECIES[id], m = model.species[id], credit = model.credits[id], seen = sightings(activity, id)
  const row = model.confusion.rows[model.confusion.labels.indexOf(id)], total = row.reduce((a, b) => a + b, 0)
  const wrong = row.map((n, i) => [model.confusion.labels[i], n]).filter(([l, n]) => l && l !== id && n)
  return (
    <Page title={nice(id)} lead={<i>{s.latin}</i>} actions={<LinkButton href="#/species"><ArrowLeft size={16} />All species</LinkButton>}>
      <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
        <figure><img src={`/species/${id}.jpg`} alt={nice(id)} className="aspect-[3/2] w-full rounded-xl object-cover" />
          <figcaption className="mt-1.5 text-xs text-ink2">Photo: <a className="underline" href={credit.url.replace('http:', 'https:')} target="_blank" rel="noreferrer">{credit.licence === 'cc0' ? 'iNaturalist, no rights reserved (CC0)' : credit.credit}</a></figcaption></figure>
        <Card title="Field notes"><dl className="space-y-3 text-sm">{[['How to recognise it', s.look], ['Where in Pakistan', s.where], ['Easily confused with', s.confused], ['Conservation status', `${s.status} (IUCN Red List, worldwide)`],
          ['By sound', SOUND_SPECIES.includes(id) ? 'Its call is recognised and used as a hint.' : 'Not recognised. There are too few open recordings of it.']].map(([k, v]) => <div key={k}><dt className="font-medium">{k}</dt><dd className="text-ink2">{v}</dd></div>)}</dl></Card>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="How well the model knows it" note={s.note}>
          <div className="space-y-2"><Score k="Precision" value={m.precision} /><Score k="Recall" value={m.recall} /></div>
          <p className="mt-4 text-sm">Out of {total} in the unseen test photos, {row[model.confusion.labels.indexOf(id)]} were found with the right name and {row.at(-1)} were missed.
            {wrong.length > 0 && ` Wrong names: ${wrong.map(([l, n]) => `${nice(l)} ${n}`).join(', ')}.`}</p>
        </Card>
        <Card title="What it learned from"><dl className="grid grid-cols-2 gap-4 text-sm">{[['Training photos', m.photos.train], ['Artificial night copies', m.photos.night], ['Photos to tune it', m.photos.val], ['Photos to test it', m.photos.test]].map(([k, v]) =>
          <div key={k}><dt className="text-ink2">{k}</dt><dd className="text-xl font-semibold">{v}</dd></div>)}</dl></Card>
      </div>
      <Card title="In your videos" flush>{seen.length ? <Table head={['Video', 'Time', 'Best confidence']}>{seen.map((a, i) => <tr key={i}><Td className="break-all">{a.video}</Td>
        <Td num><a className="underline" href={videoLink(a.job_id, a.start_s)}>{clock(a.start_s)} to {clock(a.end_s)}</a></Td><Td num>{a.conf == null ? '–' : pct(a.conf)}</Td></tr>)}</Table>
        : <Empty title="Not seen yet">No analysed video contains this species.</Empty>}</Card>
    </Page>
  )
}

export default function Species({ id }) {
  const { activity } = useData()
  if (SPECIES[id]) return <One id={id} />
  return (
    <Page title="Species guide" lead="The 8 species the model was trained on, how well it knows each one, and where it struggles. Any other animal should come out as unknown animal.">
      <ul className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">{Object.entries(SPECIES).map(([k, s]) => { const m = model.species[k], n = sightings(activity, k).length; return (
        <li key={k}><a href={`#/species/${k}`} className="group flex h-full flex-col overflow-hidden rounded-xl border border-grid bg-surface">
          <img src={`/species/${k}.jpg`} alt="" loading="lazy" className="aspect-[3/2] w-full object-cover" />
          <div className="flex flex-1 flex-col gap-3 p-4">
            <div><p className="font-semibold group-hover:underline">{nice(k)}</p><p className="text-sm text-ink2 italic">{s.latin}</p></div>
            <div className="space-y-1.5"><Score k="Precision" value={m.precision} /><Score k="Recall" value={m.recall} /></div>
            <div className="mt-auto flex flex-wrap gap-1.5"><Chip>{s.status}</Chip>{SOUND_SPECIES.includes(k) && <Chip><Volume2 size={12} />Call</Chip>}{n > 0 && <Chip>{plural(n, 'track')} in your videos</Chip>}</div>
          </div></a></li>)})}</ul>
      <p className="max-w-3xl text-sm text-ink2"><b className="text-ink">Precision:</b> when the model gives this name, how often it is right. <b className="text-ink">Recall:</b> how many of the animals in the test photos it finds. Measured on photos the model had never seen. Status: IUCN Red List, worldwide.</p>
    </Page>
  )
}
