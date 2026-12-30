import { useState, useSyncExternalStore } from 'react'
import './category-tap-bars.css'

const media = typeof window !== 'undefined' && window.matchMedia
  ? window.matchMedia('(max-width: 767px), (pointer: coarse)')
  : null

function subscribe(notify) {
  if (!media) return () => {}
  media.addEventListener('change', notify)
  return () => media.removeEventListener('change', notify)
}
const compact = () => Boolean(media?.matches)
const desktop = () => false

function TapBars({ rows, colors, column }) {
  const [picked, setPicked] = useState(null)
  const current = picked === null ? null : rows[picked]
  const peak = rows.reduce((m, item) => Math.max(m, item.count), 1)
  const digits = rows.reduce((n, item) => Math.max(n, item.text.length), 1)
  const countWidth = Math.max(4, digits * 0.57 + 1)
  const name = (row) => row.category == null || row.category === '' ? '(Blank)' : String(row.category)
  const unit = (row) => row.count === 1 ? 'record' : 'records'
  return (
    <div className="ag-count-chart" role="group" aria-label={'Record counts by ' + column}>
      <div className="ag-count-scroll">
        <div className="ag-count-bars" style={{ '--ag-slot': countWidth + 'rem' }}>
          {rows.map((row, i) => (
            <button type="button" key={i} aria-pressed={picked === i}
              aria-label={name(row) + ', ' + row.text + ' ' + unit(row)}
              title={name(row) + ' · ' + row.text + ' ' + unit(row)}
              onClick={() => setPicked(i)}>
              <span className="ag-count-track">
                <strong>{row.text}</strong>
                <span aria-hidden="true" className="ag-count-fill" style={{
                  height: (row.count / peak * 82) + '%',
                  backgroundColor: colors[i % colors.length]
                }} />
              </span>
              <span className="ag-count-label">{name(row)}</span>
            </button>
          ))}
        </div>
      </div>
      <div role="status" aria-live="polite" aria-atomic="true" className="ag-count-status">
        {current ? <><span>{name(current)}</span><strong>{current.text} {unit(current)}</strong></>
          : <span>Tap a bar to see its record count.</span>}
      </div>
    </div>
  )
}

// Keep the original chart subtree for pie charts and full-size mouse displays.
export default function CategoryTapBars({ type, data, column, colors, dataset, children }) {
  const small = useSyncExternalStore(subscribe, compact, desktop)
  if (!small || type !== 'bar' || !data.length || !colors?.length) return children
  if (!data.every(d => d && d.count != null && String(d.count).trim() !== '' &&
    Number.isSafeInteger(Number(d.count)) && Number(d.count) >= 0)) return children
  const rows = data.map(({ category, count }) => ({
    category, count: Number(count), text: Number(count).toLocaleString('en-IN')
  }))
  const chartKey = JSON.stringify([dataset, column, rows.map(r => [r.category, r.count])])
  return <TapBars key={chartKey} rows={rows} colors={colors} column={column} />
}
