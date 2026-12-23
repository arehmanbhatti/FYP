import { useEffect, useRef } from 'react'
import { BarController, BarElement, CategoryScale, Chart, LinearScale, Tooltip } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip)
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

// One series, so one colour and no legend. rows: [[label, value], ...]
export default function BarChart({ rows, label }) {
  const canvas = useRef()
  useEffect(() => {
    const media = matchMedia('(prefers-color-scheme: dark)')
    let chart
    const draw = () => {
      chart?.destroy()
      chart = new Chart(canvas.current, {
        type: 'bar',
        data: {
          labels: rows.map((r) => r[0]),
          datasets: [{ data: rows.map((r) => r[1]), backgroundColor: css('--series'), borderRadius: 4, maxBarThickness: 18 }],
        },
        options: {
          indexAxis: 'y', maintainAspectRatio: false, animation: false,
          interaction: { mode: 'nearest', axis: 'y', intersect: false },
          scales: {
            x: { beginAtZero: true, ticks: { precision: 0, color: css('--ink2') }, grid: { color: css('--grid') } },
            y: { ticks: { color: css('--ink') }, grid: { display: false } },
          },
        },
      })
    }
    draw()
    media.addEventListener('change', draw)
    return () => { media.removeEventListener('change', draw); chart.destroy() }
  }, [JSON.stringify(rows)])
  return (
    <div style={{ height: Math.max(90, rows.length * 30 + 40) }}>
      <canvas ref={canvas} role="img" aria-label={`${label}: ${rows.map((r) => r.join(' ')).join(', ')}`} />
    </div>
  )
}
