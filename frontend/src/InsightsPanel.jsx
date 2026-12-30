import { useEffect, useState, useRef } from 'react'
import {
  Database, Search, RefreshCw, CircleAlert, CheckCircle2,
  ListFilter, Info, ArrowRight, Printer, Loader2, Download
} from 'lucide-react'
import './InsightsPanel.css'

const api = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  .replace(/\/+$/, '').replace(/\/api$/, '')
const levels = [
  ['all', 'All insights', ListFilter],
  ['high', 'High priority', CircleAlert],
  ['medium', 'Medium priority', CircleAlert],
  ['positive', 'Positive findings', CheckCircle2],
  ['info', 'Observations', Info]
]
const batchSize = 12
const asText = value => typeof value === 'string' ? value.trim() : ''

function prepare(body, id) {
  if (String(body?.dataset_id) !== id || !Array.isArray(body.insights)) {
    throw new Error('Invalid response')
  }
  return body.insights.map((item, index) => {
    const title = asText(item?.title)
    const description = asText(item?.description)
    if (!title || !description) throw new Error('Incomplete insight')
    const priority = asText(item.priority).toLowerCase()
    const level = levels.slice(1).find(([key]) => key === priority) || levels[4]
    const category = asText(item.category).replaceAll('_', ' ')
    return { title, description, category, level, index,
      search: [title, description, category].join(' ').toLowerCase() }
  })
}

function ReportDownload({ id, name, modelId }) {
  const [includeML, setIncludeML] = useState(Boolean(modelId))
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const pending = useRef(null)
  useEffect(() => () => {
    pending.current?.abort()
    pending.current = null
  }, [id])

  async function download() {
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    const timer = setTimeout(() => controller.abort(), 120000)
    setBusy(true)
    setMessage('')
    try {
      const url = api + '/api/dataset/' + encodeURIComponent(id) + '/report.pdf' + (includeML && modelId ? '?model_id=' + encodeURIComponent(modelId) : '')
      const response = await fetch(url, { signal: controller.signal, cache: 'no-store' })
      if (response.status === 409) {
        if (pending.current === controller) {
          setIncludeML(false)
          setMessage('This model is unavailable. Download again without ML, or retrain it.')
        }
        return
      }
      if (response.status === 404) {
        if (pending.current === controller) setMessage('Report unavailable. Reload the saved dataset and try again.')
        return
      }
      if (!response.ok || !response.headers.get('content-type')?.includes('application/pdf')) {
        throw new Error('PDF unavailable')
      }
      const blob = await response.blob()
      const signature = await blob.slice(0, 5).text()
      if (signature !== '%PDF-') throw new Error('Invalid PDF')
      if (pending.current !== controller || controller.signal.aborted) return
      const link = document.createElement('a')
      const stem = String(name).replace(/\.[^.]+$/, '').replace(/[^a-zA-Z0-9_-]+/g,'_').slice(0,70)
      link.download = 'Astergrid_' + (stem || 'Dataset') + '_Report.pdf'
      link.href = URL.createObjectURL(blob)
      document.body.appendChild(link)
      try {
        link.click()
      } finally {
        link.remove()
        setTimeout(() => URL.revokeObjectURL(link.href), 30000)
      }
    } catch {
      if (pending.current === controller) setMessage(controller.signal.aborted
        ? 'Report timed out. Try a smaller dataset.'
        : 'Could not create the PDF. Please try again.')
    } finally {
      clearTimeout(timer)
      if (pending.current === controller) {
        pending.current = null
        setBusy(false)
      }
    }
  }
  return <div>
    <button className="di-button di-primary" type="button" onClick={download}
      title="Report for the full saved dataset, regardless of filters"
      disabled={busy} aria-busy={busy}>
      {busy ? <Loader2 size={16} className="motion-safe:animate-spin"/> : <Download size={16}/>}
      {busy ? 'Preparing PDF…' : 'Download PDF'}
    </button>
    {modelId && <label className="mt-2 flex items-center gap-2 text-xs text-slate-300">
      <input type="checkbox" checked={includeML} disabled={busy}
        onChange={event => {setIncludeML(event.target.checked); setMessage('')}} />
      Include model results
    </label>}
    {message && <p role="alert" className="mt-2 max-w-xs text-sm text-rose-300">{message}</p>}
  </div>
}

export default function InsightsPanel({ activeDataset, onNavigate, trained }) {
  const id = String(activeDataset?.dataset_id ?? '')
  const reportModelId = id && String(trained?.dataset_id ?? '') === id ? trained?.model_id : null
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState(null)
  const [level, setLevel] = useState('all')
  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(batchSize)
  const current = result?.id === id && result.attempt === attempt ? result : null
  const rows = current?.rows
  const retry = () => setAttempt(n => n + 1)

  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    let live = true
    const timer = setTimeout(() => controller.abort(), 90000)
    async function load() {
      try {
        const url = api + '/api/dataset/' + encodeURIComponent(id) + '/insights'
        const response = await fetch(url, { signal: controller.signal, cache: 'no-store' })
        if (response.status === 404) {
          if (live) setResult({ id, attempt, error: 'This dataset is unavailable. Load a saved dataset to continue.' })
          return
        }
        if (!response.ok) throw new Error('Request failed')
        const items = prepare(await response.json(), id)
        if (live) setResult({ id, attempt, rows: items, date: new Date().toLocaleString('en-IN') })
      } catch {
        if (live) setResult({ id, attempt, error: controller.signal.aborted
          ? 'Analysis took longer than 90 seconds. Try a smaller dataset or retry.'
          : 'Could not load insights. Check your connection and try again.' })
      } finally {
        clearTimeout(timer)
      }
    }
    load()
    return () => { live = false; clearTimeout(timer); controller.abort() }
  }, [id, attempt])

  function reset() {
    setQuery('')
    setLevel('all')
    setLimit(batchSize)
  }
  const openData = <button type="button" className="di-button" onClick={onNavigate}>
    Dataset Management <ArrowRight size={16} />
  </button>
  if (!id) return <section className="di"><div className="di-message">
    <Database size={24} /><h3>Choose a dataset to see insights</h3>
    <p>Upload a CSV or Excel file, or open a saved dataset.</p>{openData}
  </div></section>

  const term = query.trim().toLowerCase()
  const matched = rows?.filter(row => (level === 'all' || row.level[0] === level) &&
    row.search.includes(term)) || []
  const name = activeDataset.filename || 'Selected dataset'
  const selected = levels.find(([code]) => level === code)[1]
  const summary = levels.map(([code, label, Icon]) => ({
    code, label, Icon, count: code === 'all' ? rows?.length : rows?.filter(row => row.level[0] === code).length
  }))
  return <section className="di" aria-label="Dataset insights">
    <div className="di-top">
      <div className="di-file">
        <div className="di-symbol"><Database size={20} /></div>
        <div><h3>{name}</h3>
          {rows && <p>Last checked {current.date}</p>}
        </div>
      </div>
      {rows && <div className="di-actions">
        <button type="button" className="di-button" onClick={retry}><RefreshCw size={15} />Refresh</button>
        <button type="button" className="di-button" disabled={!matched.length}
          onClick={() => window.print()}><Printer size={15} />Print results</button>
        <ReportDownload key={JSON.stringify([id, reportModelId])} id={id} name={name} modelId={reportModelId} />
      </div>}
    </div>
    {!current && <div role="status" className="di-message"><Loader2 className="motion-safe:animate-spin" />Checking your dataset…</div>}
    {current?.error && <div className="di-message" role="alert">
      <CircleAlert /><p>{current.error}</p>
      <div className="di-actions"><button type="button" className="di-button di-primary" onClick={retry}>Retry</button>{openData}</div>
    </div>}
    {rows && <>
      <div className="di-summary" role="group" aria-label="Filter by priority">
        {summary.map(({code, label, Icon, count}) =>
          <button type="button" key={code} data-kind={code} aria-pressed={level === code}
            onClick={() => {setLevel(code); setLimit(batchSize)}}>
            <span><Icon size={16} />{label}</span><strong>{count.toLocaleString('en-IN')}</strong>
          </button>)}
      </div>
      <div className="di-panel">
        <div className="di-tools">
          <h3 aria-live="polite">{selected} <span>({matched.length})</span></h3>
          <label className="di-search"><Search size={16} /><input type="search"
            value={query} onChange={e => {setQuery(e.target.value); setLimit(batchSize)}}
            aria-label="Search insights" placeholder="Search insights" /></label>
        </div>
        {matched.slice(0, limit).map(row => {
          const [code, label, Icon] = row.level
          return <article className="di-row" key={row.index} data-kind={code}>
            <div className="di-copy">
              {row.category && <small>{row.category}</small>}
              <h4>{row.title}</h4><p>{row.description}</p>
            </div>
            <span className="di-tag"><Icon size={14} />{code === 'positive' ? 'Positive' : code === 'info' ? 'Observation' : label}</span>
          </article>
        })}
        {!matched.length && <div className="di-message">
          <p>{rows.length ? 'No insights match these filters.' : 'No findings for this dataset.'}</p>
          {rows.length > 0 && <button type="button" className="di-button" onClick={reset}>Clear filters</button>}
        </div>}
        {matched.length > limit && <div className="di-more">
          <button type="button" className="di-button" onClick={() => setLimit(n => n + batchSize)}>
            Show more ({matched.length - limit} remaining)
          </button>
        </div>}
      </div>
      <div className="di-print">
        <header><b>Astergrid AI</b><span>Dataset insights</span></header>
        <h1>{name}</h1><p>Checked {current.date}</p>
        <div className="di-totals">{summary.map(s =>
          <div key={s.code}>{s.label}<strong>{s.count}</strong></div>)}</div>
        <h2>{selected} · {matched.length} results{term && ' · Search: ' + query}</h2>
        {matched.map(row => <article key={row.index}>
          <small>{row.level[1]}{row.category && ' / ' + row.category}</small>
          <h3>{row.title}</h3><p>{row.description}</p>
        </article>)}
      </div>
    </>}
  </section>
}
