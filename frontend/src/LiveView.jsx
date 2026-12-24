import { useEffect, useState } from 'react'

const nice = (s) => (s || '').replaceAll('_', ' ')

export default function LiveView({ live }) {
  const [n, setN] = useState(0)
  const [shown, setShown] = useState(false)
  // the next frame is asked for when the last one is drawn
  const next = (ms) => setTimeout(() => setN((x) => x + 1), ms)
  useEffect(() => { if (!live.active) setShown(false) }, [live.active])

  if (!live.phone) return <p className="text-sm text-ink2">Start the project with start.bat to use a phone as camera.</p>
  if (live.error) return <p className="text-sm">The model did not load: {live.error}</p>
  if (!live.ready) return <p className="text-sm text-ink2">Loading the model…</p>
  if (!live.active) return (
    <div className="flex flex-wrap items-center gap-6">
      <img src={live.phone.qr} alt="QR code for the phone camera page" className="w-52 rounded" />
      <ol className="min-w-0 flex-1 basis-64 list-decimal space-y-1 pl-5">
        <li>Connect the phone to the same WiFi or router as this PC.</li>
        <li>Scan the code with the phone's camera.</li>
        <li>The browser warns about the certificate, because this PC made it itself. Choose Advanced, then Proceed.</li>
        <li>Press Start camera and allow camera access.</li>
        <li className="break-all text-sm text-ink2">Without a scanner, open {live.phone.url}</li>
      </ol>
    </div>
  )
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <img src={`/api/live.jpg?n=${n}`} alt="Live picture with detections" onLoad={() => { setShown(true); next(80) }} onError={() => next(500)}
        className={`max-h-[70vh] w-full rounded object-contain lg:col-span-2 ${shown ? '' : 'invisible'}`} />
      <div>
        <h3 className="mb-1 text-sm font-medium">Seeing now</h3>
        {!live.found.length && <p className="text-sm text-ink2">Nothing detected.</p>}
        <ul className="divide-y divide-grid">{live.found.map((f, i) =>
          <li key={i} className="flex justify-between py-2"><span>{nice(f.label)}</span><span className="text-ink2">{Math.round(f.conf * 100)}%</span></li>)}</ul>
      </div>
    </div>
  )
}
