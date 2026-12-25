import { STEPS, WORDS } from '../content.js'
import { Card, Chip, Page } from '../ui.jsx'

function Flow() {
  const Box = ({ n, x, y, w = 150 }) => { const s = STEPS[n]; return (
    <a href="#/how" onClick={(e) => { e.preventDefault(); document.getElementById(s.id).scrollIntoView({ block: 'start', behavior: 'smooth' }) }} aria-label={`${s.title}, go to the explanation`}>
      <rect x={x} y={y} width={w} height={58} rx={10} fill="var(--raised)" stroke="var(--grid)" /><text x={x + 14} y={y + 25} fontWeight="600" fontSize="13.5" fill="var(--ink)">{s.title}</text>
      <text x={x + 14} y={y + 43} fontSize="11.5" fill="var(--ink2)">{s.tool.split(', ').slice(0, 2).join(', ')}</text></a>) }
  const Arrow = ({ d, text, x, y }) => <><path d={d} fill="none" stroke="var(--accent)" strokeWidth="1.75" markerEnd="url(#tip)" />{text && <text x={x} y={y} fontSize="11.5" fill="var(--ink2)">{text}</text>}</>
  return (
    <div className="overflow-x-auto"><svg viewBox="0 0 960 196" className="w-full min-w-[52rem]" role="group" aria-label="Way of a video through the system">
      <defs><marker id="tip" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--accent)" /></marker></defs>
      <Arrow d="M182 96C205 96 200 45 226 45" text="pictures" x={150} y={58} /><Arrow d="M182 112C205 112 200 163 226 163" text="sound" x={160} y={158} />
      <Arrow d="M376 45H430" text="boxes" x={385} y={36} /><Arrow d="M580 45C612 45 594 96 620 96" text="tracks" x={600} y={52} /><Arrow d="M376 163H560C606 163 594 112 620 112" text="timed sounds" x={430} y={154} /><Arrow d="M750 104H792" />
      <Box n={0} x={2} y={75} w={180} /><Box n={1} x={228} y={16} w={148} /><Box n={2} x={432} y={16} w={148} /><Box n={3} x={228} y={134} w={148} /><Box n={4} x={622} y={75} w={128} /><Box n={5} x={794} y={75} w={164} /></svg></div>
  )
}

export default function How() {
  return (
    <Page title="How it works" lead="What happens between uploading a video and reading a name on the screen, and why each step is there.">
      <Card title="The way of a video" note="Click a step to jump to its explanation."><Flow /></Card>
      <ol className="space-y-4">{STEPS.map((s, i) => (
        <li key={s.id} id={s.id} className="scroll-mt-20 rounded-xl border border-grid bg-surface p-5 lg:scroll-mt-6">
          <div className="flex flex-wrap items-center gap-3"><span className="font-mono text-accent">{i + 1}</span><h2 className="text-lg font-semibold">{s.title}</h2><Chip>{s.tool}</Chip></div>
          <div className="mt-3 grid gap-x-8 gap-y-4 text-sm lg:grid-cols-3">
            <div><h3 className="font-medium">What happens</h3><p className="mt-1 text-ink2">{s.what}</p></div><div><h3 className="font-medium">Why</h3><p className="mt-1 text-ink2">{s.why}</p></div>
            <div><h3 className="font-medium">Settings</h3><ul className="mt-1 list-disc space-y-1 pl-4 text-ink2">{s.detail.map((d) => <li key={d}>{d}</li>)}</ul></div></div>
        </li>))}</ol>
      <div className="grid gap-6 lg:grid-cols-[1fr_1.4fr]">
        <Card title="Reading a box" className="self-start">
          <div className="mb-4 rounded-lg bg-[#22312a] p-6"><div className="relative mt-5 h-28 border-2 border-[#00c800]"><span className="absolute -top-6 -left-0.5 bg-[#00c800] px-1.5 text-sm leading-6 text-white [text-shadow:0_0_2px_#000]">nilgai #3 0.81</span></div></div>
          <dl className="space-y-3 text-sm"><div><dt className="font-medium">nilgai</dt><dd className="text-ink2">The name the whole track voted for. Green box: one of the 8 species. Red: person. Orange: another animal.</dd></div>
            <div><dt className="font-medium">#3</dt><dd className="text-ink2">The track number. It stays the same while the animal is in view.</dd></div><div><dt className="font-medium">0.81</dt><dd className="text-ink2">Confidence of this one box, here 81%.</dd></div></dl>
        </Card>
        <Card title="Words used here"><dl className="space-y-3 text-sm">{WORDS.map(([k, v]) => <div key={k} className="grid gap-x-4 sm:grid-cols-[7rem_1fr]"><dt className="font-medium">{k}</dt><dd className="text-ink2">{v}</dd></div>)}</dl></Card>
      </div>
    </Page>
  )
}
