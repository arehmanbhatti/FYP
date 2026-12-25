import { Bell, BookOpen, ChartColumn, Clapperboard, FolderKanban, LayoutDashboard, List, MapPin, Menu, Moon, PawPrint, Smartphone, Sun, Workflow, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { DataProvider, LiveProvider, useData, useLive } from './data.jsx'
import Activity from './pages/Activity.jsx'
import Alerts from './pages/Alerts.jsx'
import CameraMap from './pages/CameraMap.jsx'
import How from './pages/How.jsx'
import Live from './pages/Live.jsx'
import Overview from './pages/Overview.jsx'
import Performance from './pages/Performance.jsx'
import Project from './pages/Project.jsx'
import Species from './pages/Species.jsx'
import VideoDetail from './pages/VideoDetail.jsx'
import Videos from './pages/Videos.jsx'
import { useRoute } from './route.js'

const MONITOR = [['overview', 'Overview', LayoutDashboard], ['live', 'Live camera', Smartphone], ['videos', 'Videos', Clapperboard], ['activity', 'Activity log', List]]
const FULL = [['alerts', 'Alerts', Bell], ['map', 'Camera map', MapPin]]
const UNDERSTAND = [['species', 'Species guide', BookOpen], ['performance', 'Model performance', ChartColumn], ['how', 'How it works', Workflow], ['project', 'Project', FolderKanban]]
const PAGES = { overview: Overview, live: Live, videos: Videos, activity: Activity, alerts: Alerts, map: CameraMap, species: Species, performance: Performance, how: How, project: Project }

const load = () => { try { return localStorage.theme } catch { return null } }
function useTheme() {
  const [theme, setTheme] = useState(() => load() || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
  if (document.documentElement.dataset.theme !== theme) document.documentElement.dataset.theme = theme     // before the charts read their colours
  useEffect(() => { dispatchEvent(new Event('themechange')) }, [theme])
  return [theme, () => { const next = theme === 'dark' ? 'light' : 'dark'; try { localStorage.theme = next } catch { /* private mode */ } setTheme(next) }]
}

function Nav({ title, items, page, badge = {} }) {
  return <div><p className="px-3 pb-1 text-xs text-[#93ab9d]">{title}</p><ul>{items.map(([id, name, Icon]) => (
    <li key={id}><a href={`#/${id}`} aria-current={page === id ? 'page' : undefined} className={`flex items-center gap-3 rounded-lg px-3 py-2 text-[0.95rem] ${page === id ? 'bg-[#285540] text-white' : 'text-[#cfddd4] hover:bg-[#1d4030]'}`}>
      <Icon size={17} strokeWidth={1.75} />{name}{badge[id] && <span className="ml-auto rounded-full bg-[#8fdcb4] px-2 text-xs leading-5 font-medium text-[#0f2a1e]">{badge[id]}</span>}</a></li>))}</ul></div>
}

function Shell() {
  const { page, id, query } = useRoute(), { online, error, setError, videos } = useData(), live = useLive()
  const [open, setOpen] = useState(false), [theme, flip] = useTheme()
  const items = live?.full ? [...MONITOR, ...FULL] : MONITOR
  const known = PAGES[page] && (live?.full || !live || !FULL.some(([k]) => k === page)) ? page : 'overview'
  const View = PAGES[known], busy = videos.filter((v) => v.status === 'running' || v.status === 'queued').length
  useEffect(() => { setOpen(false); scrollTo(0, 0); document.title = `${[...MONITOR, ...FULL, ...UNDERSTAND].find(([k]) => k === known)[1]} · Biodiversity Monitor` }, [known, id])
  useEffect(() => { const esc = (e) => e.key === 'Escape' && setOpen(false); addEventListener('keydown', esc); return () => removeEventListener('keydown', esc) }, [])
  const brand = <a href="#/overview" className="flex items-center gap-2.5 font-semibold text-white"><PawPrint size={22} className="text-[#8fdcb4]" />Biodiversity Monitor</a>
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15.5rem_1fr]">
      <div className="sticky top-0 z-30 flex items-center justify-between bg-[#12291e] px-4 py-3 lg:hidden">{brand}
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Menu" className="rounded-md p-1.5 text-white">{open ? <X size={22} /> : <Menu size={22} />}</button></div>
      <nav aria-label="Main" className={`${open ? 'flex' : 'hidden'} fixed inset-x-0 top-[3.4rem] bottom-0 z-30 flex-col gap-6 overflow-y-auto bg-[#12291e] p-3 lg:sticky lg:top-0 lg:flex lg:h-screen`}>
        <div className="hidden px-3 pt-3 lg:block">{brand}</div>
        <Nav title="Monitor" items={items} page={known} badge={{ live: live?.active && 'On', videos: busy > 0 && busy }} />
        <Nav title="Understand" items={UNDERSTAND} page={known} />
        <div className="mt-auto space-y-2 px-3 pb-2 text-sm text-[#cfddd4]">
          <p className="flex items-center gap-2" role="status"><span aria-hidden className={`size-2 rounded-full ${online ? 'bg-[#5cc193]' : 'bg-[#f08d82]'}`} />{online ? 'Connected' : 'Server not reachable'}</p>
          <button type="button" onClick={flip} className="flex items-center gap-2 hover:text-white">{theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}{theme === 'dark' ? 'Light colours' : 'Dark colours'}</button>
        </div>
      </nav>
      <main className="mx-auto w-full max-w-[84rem] min-w-0 px-4 py-6 sm:px-8 sm:py-8">
        {error && <p role="alert" className="mb-5 flex items-start justify-between gap-4 rounded-lg border border-bad bg-surface p-3 text-sm">{error}<button type="button" className="underline" onClick={() => setError('')}>Dismiss</button></p>}
        {known === 'videos' && id ? <VideoDetail key={id} id={id} t={query.t} /> : <View id={id} />}
      </main>
    </div>
  )
}

export default function App() {
  return <DataProvider><LiveProvider><Shell /></LiveProvider></DataProvider>
}
