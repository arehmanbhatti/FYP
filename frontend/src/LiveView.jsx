import { useEffect, useState } from 'react'
import { nice, pct } from './format.js'
import { Empty, Label } from './ui.jsx'

export default function LiveView({ live }) {
  const [n, setN] = useState(0)
  const [shown, setShown] = useState(false)
  // the next frame is asked for when the last one is drawn
  const next = (ms) => setTimeout(() => setN((x) => x + 1), ms)
  useEffect(() => { if (!live.active) setShown(false) }, [live.active])

  if (!live.phone) return <Empty title="The phone camera is off">Start the project with start.bat to use a phone as camera.</Empty>
  if (live.error) return <Empty title="The model did not load">{live.error}</Empty>
  if (!live.ready) return <Empty title="Loading the model…">This takes a few seconds after a start.</Empty>
  if (!live.active) return (
    <div className="flex flex-wrap items-center gap-8">
      <img src={live.phone.qr} alt="QR code for the phone camera page" className="w-56 rounded-lg" />
      <div className="min-w-0 flex-1 basis-72"><ol className="list-decimal space-y-2 pl-5 marker:font-mono marker:text-accent">
        <li>Connect the phone to the same WiFi or router as this PC.</li>
        <li>Scan the code with the phone's camera.</li>
        <li>The browser warns about the certificate, because this PC made it itself. Choose Advanced, then Proceed.</li>
        <li>Press Start camera and allow camera access.</li>
      </ol><p className="mt-4 text-sm break-all text-ink2">Without a scanner, open {live.phone.url}</p></div>
    </div>
  )
  return (
    <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
      <img src={`/api/live.jpg?n=${n}`} alt="Live picture with detections" onLoad={() => { setShown(true); next(80) }} onError={() => next(500)}
        className={`max-h-[70vh] w-full rounded-lg bg-black object-contain ${shown ? '' : 'invisible'}`} />
      <div>
        <h3 className="font-medium">In view now</h3>
        {!live.found.length && <p className="mt-1 text-sm text-ink2">Nothing detected.</p>}
        <ul className="mt-1 divide-y divide-grid">{live.found.map((f) =>
          <li key={f.id} className="flex justify-between py-2"><span className="flex items-baseline gap-2"><Label label={f.label} />{f.state && <span className="text-sm text-ink2">{f.state === 'moving' ? 'moving' : 'in place'}</span>}</span><span className="font-mono text-sm text-ink2" aria-label={`${nice(f.label)} confidence`}>{pct(f.conf)}</span></li>)}</ul>
        <p className="mt-4 text-sm text-ink2">{live.fps} pictures per second</p>
      </div>
    </div>
  )
}
