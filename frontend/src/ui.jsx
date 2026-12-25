import { useState } from 'react'
import { Info as InfoIcon } from 'lucide-react'
import { kindOf, nice } from './format.js'

const KIND = { animal: 'bg-animal', person: 'bg-person', unknown: 'bg-unknown', danger: 'bg-danger' }
export const kindClass = (kind) => KIND[kind]
export const SOUND_KIND = { threat: ['danger', 'Danger sound'], human: ['person', 'Human sound'], animal: ['animal', 'Animal sound'] }

export function Page({ title, lead, actions, children }) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 max-w-3xl"><h1 className="text-[1.7rem] leading-tight font-semibold tracking-tight break-words">{title}</h1>
          {lead && <p className="mt-1.5 text-ink2">{lead}</p>}</div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
      {children}
    </div>
  )
}

export function Card({ title, note, right, children, className = '', flush }) {
  return (
    <section className={`min-w-0 rounded-xl border border-grid bg-surface ${className}`}>
      {title && <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 px-5 pt-4">
        <div className="min-w-0"><h2 className="font-semibold">{title}</h2>{note && <p className="mt-0.5 max-w-3xl text-sm text-ink2">{note}</p>}</div>{right}</div>}
      <div className={flush ? 'pt-3' : 'p-5'}>{children}</div>
    </section>
  )
}

export function Stat({ label, value, help }) {
  return (
    <div className="min-w-0 bg-surface p-4 last:odd:col-span-2 lg:last:odd:col-span-1">
      <div className="text-sm text-ink2">{label}</div>
      <div className="mt-0.5 text-[1.75rem] leading-tight font-semibold tracking-tight">{value}</div>
      {help && <div className="mt-1 text-xs text-ink2">{help}</div>}
    </div>
  )
}
export const Stats = ({ children, className = '' }) =>
  <div className={`grid gap-px overflow-hidden rounded-xl border border-grid bg-grid ${className}`}>{children}</div>

// A word with its meaning. Opens on click or tap, so it also works on a phone.
export function Hint({ label, children }) {
  const [open, setOpen] = useState(false)
  return (
    <span className="relative inline-flex">
      <button type="button" aria-label={`What does "${label}" mean?`} aria-expanded={open} onClick={() => setOpen(!open)} onBlur={() => setOpen(false)}
        className="text-ink2 hover:text-ink"><InfoIcon size={15} /></button>
      {open && <span role="note" className="absolute top-6 right-0 z-20 w-64 rounded-lg border border-grid bg-surface p-3 text-left text-sm font-normal text-ink shadow-lg">{children}</span>}
    </span>
  )
}

export const Dot = ({ kind }) => <span aria-hidden className={`inline-block size-2.5 shrink-0 rounded-full ${KIND[kind]}`} />
export const Label = ({ label, kind }) => <span className="inline-flex items-center gap-2"><Dot kind={kind ?? kindOf(label)} />{nice(label)}</span>
export const Chip = ({ children }) => <span className="inline-flex items-center gap-1.5 rounded-full border border-grid bg-raised px-2.5 py-0.5 text-xs">{children}</span>

const SURE = { high: ['text-ink', 'Model is sure', 3], medium: ['text-warn', 'Model is fairly sure', 2], low: ['text-bad', 'Model is unsure', 1] }
export function Sureness({ level }) {
  if (!level) return null
  const [cls, text, n] = SURE[level]
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-medium whitespace-nowrap ${cls}`}>
      <span aria-hidden className="flex items-end gap-0.5">{[1, 2, 3].map((i) => <i key={i} className={`w-1 rounded-sm bg-current ${i > n ? 'opacity-25' : ''}`} style={{ height: 3 + i * 3 }} />)}</span>{text}</span>
  )
}

export function Meter({ value, label, className = 'bg-series' }) {
  return <div role="img" aria-label={label} className="h-2 w-full overflow-hidden rounded-full bg-grid"><div className={`h-full rounded-full ${className}`} style={{ width: `${value * 100}%` }} /></div>
}

const BTN = { main: 'bg-accent text-on-accent hover:opacity-90', plain: 'border border-grid bg-surface hover:bg-raised', bad: 'border border-grid bg-surface text-bad hover:bg-raised' }
const btn = (look) => `inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-opacity disabled:opacity-50 ${BTN[look]}`
export const Button = ({ look = 'plain', ...p }) => <button type="button" {...p} className={btn(look)} />
export const LinkButton = ({ look = 'plain', ...p }) => <a {...p} className={btn(look)} />
export const field = 'rounded-lg border border-grid bg-surface px-2.5 py-1.5 text-sm'

export const Empty = ({ title, children }) => <div className="py-6 text-center"><p className="font-medium">{title}</p><p className="mx-auto mt-1 max-w-md text-sm text-ink2">{children}</p></div>

export function Table({ head, children, className = '' }) {
  return <div className={`overflow-x-auto ${className}`}><table className="w-full text-left text-sm">
    <thead><tr className="border-b border-grid text-ink2">{head.map((h, i) => <th key={i} scope="col" className="px-5 py-2 font-medium whitespace-nowrap">{h}</th>)}</tr></thead>
    <tbody className="divide-y divide-grid">{children}</tbody></table></div>
}
export const Td = ({ num, className = '', ...p }) => <td {...p} className={`px-5 py-2.5 align-top ${num ? 'font-mono text-[0.82rem] whitespace-nowrap' : ''} ${className}`} />
