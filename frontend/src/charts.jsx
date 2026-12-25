import { useEffect, useRef } from 'react'
import { BarController, BarElement, CategoryScale, Chart, Legend, LineController, LineElement, LinearScale, PointElement, Tooltip } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, Legend, LineController, LineElement, LinearScale, PointElement, Tooltip)
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

// Draws again when the theme changes, because a canvas does not follow CSS variables.
function useChart(make, deps) {
  const canvas = useRef()
  useEffect(() => {
    let chart
    const draw = () => {
      chart?.destroy()
      Chart.defaults.font.family = css('--font-sans') || '"Archivo Variable", system-ui, sans-serif'
      Chart.defaults.color = css('--ink2')
      chart = new Chart(canvas.current, make())
    }
    draw()
    let on = true
    document.fonts.load('12px "Archivo Variable"').then((f) => f.length && on && draw(), () => {})
    addEventListener('themechange', draw)
    return () => { on = false; removeEventListener('themechange', draw); chart.destroy() }
  }, deps)
  return canvas
}
const legend = () => ({ position: 'top', align: 'start', labels: { color: css('--ink'), boxWidth: 10, boxHeight: 10, useBorderRadius: true, borderRadius: 2 } })

// series: [{ name, color: '--series', values }]. Horizontal bars.
export function Bars({ labels, series, label, max, percent }) {
  const show = (v) => (percent ? `${Math.round(v * 100)}%` : v)
  const canvas = useChart(() => ({
    type: 'bar',
    data: { labels, datasets: series.map((s) => ({ label: s.name, data: s.values, backgroundColor: css(s.color), borderRadius: 4, maxBarThickness: 14, categoryPercentage: 0.7, barPercentage: 0.88 })) },
    options: {
      indexAxis: 'y', maintainAspectRatio: false, animation: false, interaction: { mode: 'index', axis: 'y', intersect: false },
      scales: { x: { beginAtZero: true, max, border: { display: false }, ticks: { precision: percent ? undefined : 0, callback: show }, grid: { color: css('--grid') } },
        y: { border: { color: css('--grid') }, ticks: { color: css('--ink') }, grid: { display: false } } },
      plugins: { legend: series.length > 1 ? legend() : { display: false }, tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${show(c.parsed.x)}` } } },
    },
  }), [JSON.stringify([labels, series])])
  return <div className="relative" style={{ height: labels.length * (series.length > 1 ? 40 : 32) + (series.length > 1 ? 70 : 36) }}><canvas ref={canvas} role="img" aria-label={label} /></div>
}

export function Lines({ x, series, label, xTitle, max, percent }) {
  const canvas = useChart(() => ({
    type: 'line',
    data: { labels: x, datasets: series.map((s) => ({ label: s.name, data: s.values, borderColor: css(s.color), backgroundColor: css(s.color), borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, tension: 0.2 })) },
    options: {
      maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
      scales: { x: { title: { display: true, text: xTitle }, border: { color: css('--grid') }, grid: { display: false }, ticks: { maxTicksLimit: 11, maxRotation: 0 } },
        y: { max, border: { display: false }, grid: { color: css('--grid') }, ticks: { callback: (v) => (percent ? `${Math.round(v * 100)}%` : v) } } },
      plugins: { legend: legend(), tooltip: { callbacks: { title: (c) => `${xTitle} ${c[0].label}`, label: (c) => ` ${c.dataset.label}: ${percent ? `${(c.parsed.y * 100).toFixed(1)}%` : c.parsed.y}` } } },
    },
  }), [])
  return <div className="relative h-72"><canvas ref={canvas} role="img" aria-label={label} /></div>
}
