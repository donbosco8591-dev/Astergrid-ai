import ExcelImportSummary from './ExcelImportSummary.jsx'
import ExcelFormulaIntegrity from './ExcelFormulaIntegrity.jsx'
import './astergrid-mobile.css'
import './astergrid-sidebar.css'
import astergridMark from './astergrid-mark.svg'
import AppearanceSettings from './AppearanceSettings.jsx'
import InsightsPanel from './InsightsPanel.jsx'
import ExplainableAI from './ExplainableAI.jsx'
import PredictiveAnalytics from './PredictiveAnalytics.jsx'
import AnalyticsDashboard from './AnalyticsDashboard.jsx'
import AIAssistant from './AIAssistant.jsx'
import { useEffect, useState } from 'react'
import { checkBackend, uploadDataset, getSavedDatasets, loadSavedDataset, getCleaningInformation, applyCleaning, getDatasetDownloadUrl } from './api.js'
import {
  BrainCircuit,
  LayoutDashboard,
  Database,
  Sparkles,
  ChartNoAxesCombined,
  MessageSquare,
  TrendingUp,
  FileText,
  Settings,
  UploadCloud,
  ShieldCheck,
  Table2,
  CircleAlert,
  ArrowRight,
  Menu,
  X
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'Dataset Management', icon: Database },
  { name: 'Data Cleaning', icon: Sparkles },
  { name: 'Data Analytics', icon: ChartNoAxesCombined },
  { name: 'AI Assistant', icon: MessageSquare },
  { name: 'Predictive Analytics', icon: TrendingUp },
  { name: 'Explainable AI', icon: BrainCircuit },
  { name: 'Insights & Reports', icon: FileText },
  { name: 'Settings', icon: Settings }
]

const metrics = [
  { name: 'Total Records', icon: Database },
  { name: 'Total Columns', icon: Table2 },
  { name: 'Missing Values', icon: CircleAlert },
  { name: 'Data Quality', icon: ShieldCheck }
]

function CleaningPanel({ dataset, onSaved, onNavigate }) {
  const id = dataset?.dataset_id
  const [info, setInfo] = useState(null)
  const [methods, setMethods] = useState({})
  const [confirmedMarkers, setConfirmedMarkers] = useState([])

  function toggleMarker(column, marker, checked) {
    setConfirmedMarkers(old => {
      const remaining = old.filter(
        item => item.column !== column || item.marker !== marker
      )
      return checked
        ? [...remaining, {column, marker}]
        : remaining
    })
  }
  const [duplicates, setDuplicates] = useState(false)
  const [outliers, setOutliers] = useState([])
  const [loading, setLoading] = useState(true)
  const [applying, setApplying] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  useEffect(() => {
    if (!id) return
    setConfirmedMarkers([])
    setMethods({})
    setDuplicates(false)
    setOutliers([])
    setInfo(null)
    setResult(null)
    setError('')
    setLoading(true)
    let active = true
    getCleaningInformation(id).then(data => {
      if (active) setInfo(data)
    }).catch(err => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id])
  async function runCleaning() {
    if (applying) return
    setApplying(true); setError(''); setResult(null)
    try {
      const markerPayload = Object.create(null)

      for (const item of confirmedMarkers) {
        if (!markerPayload[item.column]) {
          markerPayload[item.column] = []
        }
        markerPayload[item.column].push(item.marker)
      }

      const data = await applyCleaning(id, {
        missing_methods: methods,
        remove_duplicates: duplicates,
        outlier_columns: outliers,
        confirmed_markers: markerPayload
      })
      setResult(data)
      await onSaved()
    } catch (err) { setError(err.message || 'Cleaning failed.') }
    finally { setApplying(false) }
  }
  const panel = 'rounded-2xl border border-slate-800 bg-[#101827] p-6'
  const button = 'rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold hover:bg-violet-500 disabled:opacity-50'
  if (!id) return <section className={panel}><h2 className="text-2xl font-bold">Data Cleaning</h2><p className="my-4 text-slate-400">Load or upload a dataset first.</p><button className={button} onClick={onNavigate}>Dataset Management</button></section>
  const a = info?.analysis
  const selectedMarkerCount = (
    a?.missing_marker_report?.markers || []
  ).reduce((total, item) => {
    const checked = confirmedMarkers.some(
      m => m.column === item.column && m.marker === item.marker
    )
    return total + (checked ? item.affected_rows : 0)
  }, 0)

  const selected = Object.values(methods).some(
    m => m !== 'skip'
  ) || duplicates || outliers.length > 0 ||
    confirmedMarkers.length > 0
  return <div className="space-y-5">
    <section className={panel}>
      <h2 className="flex items-center gap-3 text-2xl font-bold"><Sparkles className="text-violet-400"/> Data Cleaning</h2>
      <p className="mt-2 text-slate-400">Inspect issues and choose treatments. Your original dataset stays unchanged.</p>
      <p className="mt-4 break-all text-violet-300">Active dataset: {dataset.filename}</p>
      {loading && <p className="mt-4">Inspecting dataset…</p>}
      {error && <p role="alert" className="mt-4 text-red-400">{error}</p>}
      {a && <div className="mt-5 grid gap-3 sm:grid-cols-3">{[['Missing values',a.missing_values],['Duplicate rows',a.duplicate_rows],['Outlier flags',info.outliers.reduce((n,o)=>n+o.outlier_count,0)]].map(([label,value])=><div key={label} className="rounded-xl bg-slate-900 p-4"><p className="text-sm text-slate-400">{label}</p><p className="mt-2 text-3xl font-bold text-amber-300">{value}</p></div>)}</div>}
    </section>
    {a && <section className={panel}>
      <h3 className="text-lg font-semibold">Missing Value Treatment</h3>
      <p className="mt-2 text-sm text-slate-400">Rule-based suggestions are optional. Review the meaning of each column before filling or dropping values.</p>
      <div className="mt-4 space-y-3">{info.recommendations.filter(r=>r.issue==='Missing values').map(r=><div key={r.column} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-700 p-4"><div><p className="font-medium">{r.column}</p><p className="text-sm text-slate-400">
  {r.affected_rows.toLocaleString()} missing
  {r.missing_percentage != null && (
    <> · {r.missing_percentage}%</>
  )}
</p>

<div className="mt-2 flex flex-wrap items-center gap-2">
  <span className="text-sm font-medium text-violet-300">
    Recommended: {r.recommended_method}
  </span>

  {r.risk_level && (
    <span className={
      "rounded-full px-2 py-1 text-xs font-medium " +
      (r.risk_level === "high"
        ? "bg-red-500/10 text-red-400"
        : r.risk_level === "medium"
        ? "bg-amber-500/10 text-amber-300"
        : "bg-emerald-500/10 text-emerald-400")
    }>
      {r.risk_level.toUpperCase()} RISK
    </span>
  )}
</div>

{r.reason && (
  <p className="mt-2 max-w-xl text-xs leading-relaxed text-slate-400">
    {r.reason}
  </p>
)}

{r.observed_values != null && (
  <p className="mt-1 text-xs text-slate-500">
    Observed values: {r.observed_values.toLocaleString()}
  </p>
)}</div><select aria-label={'Treatment for '+r.column} disabled={applying} className="rounded-lg border border-slate-700 bg-slate-900 p-2" value={methods[r.column] || 'skip'} onChange={e=>setMethods(old=>({...old,[r.column]:e.target.value}))}><option value="skip">Skip</option>{a.numeric_columns.includes(r.column) && <><option value="mean">Mean</option><option value="median">Median</option></>}<option value="mode">Mode</option><option value="drop">Drop affected rows</option></select></div>)}</div>
      
      {!a.missing_values && !a.potential_missing_values &&
        <p className="mt-3 text-emerald-400">
          No missing values or recognized missing markers detected.
        </p>
      }

      {a.missing_marker_report && (
        <section className="mt-6 rounded-2xl border border-slate-700 bg-slate-900/50 p-5">
          <h3 className="text-lg font-semibold">
            Intelligent Missing Value Detection
          </h3>

          <p className="mt-2 text-sm text-slate-400">
            Identifies potential missing markers without
            automatically changing your data.
          </p>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-700 p-4">
              <p className="text-sm text-slate-400">
                Standard missing values
              </p>
              <p className="mt-2 text-2xl font-bold">
                {a.missing_marker_report.standard_missing.toLocaleString()}
              </p>
            </div>

            <div className="rounded-xl border border-amber-500/30 p-4">
              <p className="text-sm text-slate-400">
                Potential missing values
              </p>
              <p className="mt-2 text-2xl font-bold text-amber-400">
                {a.missing_marker_report.potential_missing.toLocaleString()}
              </p>
            </div>
          </div>

          {a.missing_marker_report.markers.length > 0 ? (
            <>
              <div className="mt-5 max-h-80 overflow-auto">
                <table className="w-full text-left text-sm">
                  <thead className="text-slate-400">
                    <tr>
                      <th className="p-3">Column</th>
                      <th className="p-3">Marker</th>
                      <th className="p-3">Confirm</th>
                      <th className="p-3">Affected</th>
                      <th className="p-3">Percentage</th>
                    </tr>
                  </thead>

                  <tbody>
                    {a.missing_marker_report.markers.map((item, i) => (
                      <tr key={i} className="border-t border-slate-700">
                        <td className="p-3">{item.column}</td>
                        <td className="p-3 text-amber-400">
                          {item.marker === "" ? "(Blank)" : item.marker}
                        </td>
                        <td className="p-3">
                          <input
                            type="checkbox"
                            className="h-4 w-4 accent-violet-500"
                            disabled={applying}
                            aria-label={'Confirm marker in ' + item.column + ': ' + item.marker}
                            checked={confirmedMarkers.some(
                              m => m.column === item.column &&
                                m.marker === item.marker
                            )}
                            onChange={e => toggleMarker(
                              item.column,
                              item.marker,
                              e.target.checked
                            )}
                          />
                        </td>
                        <td className="p-3">
                          {item.affected_rows.toLocaleString()}
                        </td>
                        <td className="p-3">{item.percentage}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-4 rounded-xl border border-violet-500/30 p-4">
                <p className="text-sm text-slate-400">
                  Selected cells for conversion
                </p>
                <p className="mt-2 text-2xl font-bold text-violet-300">
                  {selectedMarkerCount.toLocaleString()}
                </p>
              </div>

              <p className="mt-4 text-xs text-amber-300">
                These values require review before conversion.
                They may represent legitimate data.
              </p>
            </>
          ) : (
            <p className="mt-4 text-sm text-emerald-400">
              No recognized potential missing markers found.
            </p>
          )}

          <p className="mt-4 text-xs text-slate-400">
            Confirmed markers will be converted to missing values when you apply cleaning. Your original dataset remains unchanged.
          </p>
        </section>
      )}

      <h3 className="mt-6 text-lg font-semibold">Duplicate Removal</h3>
      <label className="mt-3 flex items-center gap-3"><input type="checkbox" disabled={applying || !a.duplicate_rows} checked={duplicates} onChange={e=>setDuplicates(e.target.checked)} className="accent-violet-500"/> Remove duplicate rows ({a.duplicate_rows})</label>
      <h3 className="mt-6 text-lg font-semibold">Outlier Detection (IQR)</h3>
      <p className="mt-2 text-sm text-amber-300">Outliers may be valid. Clipping changes values; select only if appropriate. Bounds are recalculated during cleaning.</p>
      {info.outliers.map(o=><label key={o.column} className="mt-3 flex items-center gap-3 rounded-xl border border-slate-700 p-4"><input type="checkbox" disabled={applying} checked={outliers.includes(o.column)} onChange={e=>setOutliers(old=>e.target.checked?[...old,o.column]:old.filter(c=>c!==o.column))} className="accent-violet-500"/><span>{o.column} · {o.outlier_count} flagged <span className="block text-xs text-slate-400">Bounds: {o.lower_bound.toFixed(2)} to {o.upper_bound.toFixed(2)}</span></span></label>)}
      {!info.outliers.length && <p className="mt-3 text-slate-400">No IQR outliers flagged.</p>}
      <button disabled={!selected || applying} onClick={runCleaning} className={'mt-6 '+button}>{applying?'Cleaning…':'Apply Cleaning & Save Copy'}</button>
    </section>}
    {result && <section className={panel}><h3 className="text-xl font-semibold text-emerald-400">Cleaned dataset saved</h3><p className="mt-2 break-all text-slate-400">{result.filename}</p><div className="mt-5 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="text-slate-400"><th className="p-3">Metric</th><th>Before</th><th>After</th></tr></thead><tbody>{[['Records','total_rows'],['Missing values','missing_values'],['Duplicate rows','duplicate_rows'],['Quality score','quality_score']].map(([label,key])=><tr key={key} className="border-t border-slate-800"><td className="p-3">{label}</td><td>{result.report.before[key]}{key==='quality_score'?'%':''}</td><td>{result.report.after[key]}{key==='quality_score'?'%':''}</td></tr>)}</tbody></table></div><p className="mt-3 text-xs text-slate-400">Quality score measures completeness and uniqueness, not accuracy.</p><h4 className="mt-5 font-semibold">Operations performed</h4>{result.report.operations.map((op,i)=><p key={i} className="mt-2 text-sm text-slate-300">{op.column ? op.column+' · ' : ''}{op.operation} · {op.affected_values ?? op.removed_rows ?? 0} affected</p>)}<div className="mt-6 flex flex-wrap gap-3"><a className={button} href={getDatasetDownloadUrl(result.cleaned_dataset_id)}>Download Cleaned CSV</a><button className="rounded-xl border border-slate-700 px-5 py-3 text-sm" onClick={onNavigate}>View Saved Datasets</button></div></section>}
  </div>
}

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [agCompact, setAgCompact] = useState(() => {
    try {
      return window.localStorage.getItem('astergrid.sidebar.v2') === 'compact'
    } catch {
      return false
    }
  })

  function toggleAgSidebar() {
    const next = !agCompact
    setAgCompact(next)
    try {
      window.localStorage.setItem('astergrid.sidebar.v2', next ? 'compact' : 'expanded')
    } catch {
      // The current view can still change without browser storage.
    }
  }

  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [file, setFile] = useState(null)

  const [analysis, setAnalysis] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState([])
  const [historyBusy, setHistoryBusy] = useState(true)
  const [historyLoaded, setHistoryLoaded] = useState(false)
  const [historyError, setHistoryError] = useState('')
  const [activeDataset, setActiveDataset] = useState(null)
  const [mlSession, setMlSession] = useState({})

  useEffect(() => {
    setMlSession({})
  }, [activeDataset?.dataset_id])
  const [backend, setBackend] = useState('Checking')

  useEffect(() => {
    let active = true
    async function refresh() {
      try {
        const data = await checkBackend()
        if (active) setBackend(data.status === 'online' ? 'Online' : 'Offline')
      } catch {
        if (active) setBackend('Offline')
      }
    }
    refresh()
    const timer = setInterval(refresh, 10000)
    return () => { active = false; clearInterval(timer) }
  }, [])

  async function refreshHistory() {
    setHistoryBusy(true)
    setHistoryError('')
    try {
      const data = await getSavedDatasets()
      if (!Array.isArray(data?.datasets)) {
        throw new Error('Invalid dataset history response.')
      }
      setSaved(data.datasets)
      setHistoryLoaded(true)
    } catch (err) {
      setHistoryError(err.message || 'Unable to load history.')
    } finally {
      setHistoryBusy(false)
    }
  }

  useEffect(() => {
    refreshHistory()
  }, [])

  async function restoreDataset(id) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const data = await loadSavedDataset(id)
      if (!data.analysis) throw new Error('No analysis returned.')
      setFile(null)
      setAnalysis(data.analysis)
      setActiveDataset(data.metadata)
    } catch (err) {
      setError(err.message || 'Unable to load dataset.')
    } finally {
      setBusy(false)
    }
  }

  async function analyzeFile() {
    if (!file || busy) return
    setBusy(true)
    setError('')
    setAnalysis(null)
    setActiveDataset(null)
    try {
      const data = await uploadDataset(file)
      if (data.status !== 'success' || !data.analysis) {
        throw new Error('No analysis returned by backend.')
      }
      setAnalysis(data.analysis)
      setActiveDataset(data.metadata)
      await refreshHistory()
    } catch (err) {
      setError(err.message || 'Upload failed.')
    } finally {
      setBusy(false)
    }
  }

  const values = [analysis?.total_rows, analysis?.total_columns,
    analysis?.missing_values, analysis ? `${analysis.quality_score}%` : null]
  const preview = Array.isArray(analysis?.preview) ? analysis.preview : []
  const columns = [...new Set(preview.flatMap(row => Object.keys(row ?? {})))]

  function previewTable() {
    return preview.length ? (
      <div className="mt-5 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-800 text-slate-300"><tr>
            {columns.map(col => <th key={col} className="p-3 whitespace-nowrap">{col}</th>)}
          </tr></thead>
          <tbody>{preview.map((row, i) => <tr key={i} className="border-b border-slate-800">
            {columns.map(col => <td key={col} className="p-3 whitespace-nowrap">{row[col] == null ? '—' : String(row[col])}</td>)}
          </tr>)}</tbody>
        </table>
      </div>
    ) : <p className="mt-4 text-sm text-slate-400">No preview rows available.</p>
  }

  function navigate(page) {
    setActivePage(page)
    setSidebarOpen(false)
  }

  return (
    <div className="min-h-screen bg-[#080D19] text-slate-100">

      {/* Sidebar */}
      <aside id="ag-navigation" data-compact={agCompact}
        className={`fixed inset-y-0 left-0 z-50 w-64
        border-r border-slate-800 bg-[#0F1626]
        flex flex-col transition-transform
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0`}
      >
        <div className="flex items-center gap-3 px-5 py-8" data-brand="astergrid">
          <div style={{ width: 43, height: 43, padding: 4, flexShrink: 0, borderRadius: 12,
            background: 'linear-gradient(140deg, #202137, #0a0b15)',
            boxShadow: 'inset 0 0 0 1px #8484b048' }}>
            <img src={astergridMark} width="35" height="35" alt="" />
          </div>
          <div style={{ minWidth: 0 }}>
            <h1 style={{fontSize: 20, fontWeight: 700, letterSpacing: '-0.035em', lineHeight: 1.25, whiteSpace: 'nowrap'}}>
              Astergrid <span className="text-violet-400" style={{fontWeight: 550}}>AI</span>
            </h1>
            <p className="text-xs text-slate-400" style={{marginTop: 2}}>Data Intelligence</p>
          </div>

          <button
            className="ml-auto lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <p className="px-6 pb-3 text-xs font-semibold
          tracking-widest text-slate-500">
          WORKSPACE
        </p>

        <nav className="flex-1 space-y-2 overflow-y-auto px-3">
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              type="button"
              aria-label={name}
              aria-current={activePage === name ? 'page' : undefined}
              title={agCompact ? name : undefined}
              onClick={() => navigate(name)}
              className={`flex w-full items-center gap-3
                rounded-xl px-4 py-3 text-left text-sm
                transition-colors
                ${activePage === name
                  ? 'bg-violet-600/20 text-violet-300'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                }`}
            >
              <Icon size={19} />
              <span className="ag-nav-text">{name}</span>
            </button>
          ))}
        </nav>

        <div className="m-4 rounded-xl border
          border-slate-800 bg-slate-900 p-4">
          <div className="flex items-center gap-2">
            <ShieldCheck size={18} className="text-emerald-400" />
            <span className="text-sm font-medium">
              Local Workspace
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Astergrid AI · Version 2.0
          </p>
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="min-h-screen lg:ml-64">

        {/* Top Navigation */}
        <header className="flex items-center justify-between
          border-b border-slate-800 px-6 py-5">

          <div className="flex items-center gap-3">
            <button
              type="button"
              className="ag-panel-switch"
              onClick={toggleAgSidebar}
              aria-controls="ag-navigation"
              aria-expanded={!agCompact}
              aria-label={agCompact ? 'Expand sidebar' : 'Collapse sidebar'}
              title={agCompact ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              <svg viewBox="0 0 24 24" width="20" height="20" stroke="currentColor"
                fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
                aria-hidden="true">
                <rect x="2.5" y="3.5" width="19" height="17" rx="3" />
                <path d="M9 4v16" />
                <path d={agCompact ? 'M14 9l3 3-3 3' : 'M17 9l-3 3 3 3'} />
              </svg>
            </button>
            <button
              className="lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={24} />
            </button>

            <div>
              <p className="text-xs text-slate-500">Workspace</p>
              <h2 className="text-lg font-semibold">{activePage}</h2>
            </div>
          </div>

          {backend === 'Offline' && (
            <span role="status" className="text-sm text-amber-300">
              Connection unavailable. Refresh to retry.
            </span>
          )}
        </header>

        <div className="ag-workspace-content mx-auto max-w-[1600px] space-y-7 p-6 lg:p-8">

          {activePage !== 'Settings' && (
            <>
              <ExcelFormulaIntegrity dataset={activeDataset} />

              {['Dashboard', 'Dataset Management'].includes(activePage) && (
                <ExcelImportSummary dataset={activeDataset} />
              )}
            </>
          )}

          {activePage === 'Settings' ? (
            <AppearanceSettings />
          ) : activePage === 'Dashboard' ? (
            <>
              {/* Welcome Banner */}
              <section className="ag-dashboard-hero relative overflow-hidden rounded-3xl
                border border-violet-500/20 bg-gradient-to-br
                from-[#17152F] via-[#111827] to-[#0F172A] p-8 lg:p-12">

                <p className="mb-4 text-xs font-semibold
                  tracking-widest text-violet-400">
                  INTELLIGENT DATA ANALYTICS
                </p>

                <h2 className="max-w-3xl text-3xl font-bold
                  leading-tight lg:text-5xl">
                  Turn your data into
                  <span className="block text-violet-400">
                    smarter decisions.
                  </span>
                </h2>

                <p className="mt-5 max-w-xl text-sm
                  leading-relaxed text-slate-400 lg:text-base">
                  Analyze datasets, discover meaningful insights,
                  build predictive models and create professional
                  reports in one intelligent workspace.
                </p>

                <div className="mt-8 flex flex-wrap gap-3">
                  <button
                    onClick={() => navigate('Dataset Management')}
                    className="flex items-center gap-2 rounded-xl
                      bg-violet-600 px-5 py-3 text-sm font-semibold
                      hover:bg-violet-500"
                  >
                    <UploadCloud size={19} />
                    Upload Dataset
                  </button>

                  <button
                    onClick={() => navigate('AI Assistant')}
                    className="flex items-center gap-2 rounded-xl
                      border border-slate-700 px-5 py-3 text-sm
                      hover:bg-slate-800"
                  >
                    <MessageSquare size={18} />
                    Ask AI
                  </button>
                </div>
              </section>

              {activeDataset && <p className="text-sm text-violet-300">Active dataset: {activeDataset.filename}</p>}
              {/* Dataset Metrics */}
              <section className="ag-metric-grid grid grid-cols-1 gap-4
                sm:grid-cols-2 xl:grid-cols-4">

                {metrics.map(({ name, icon: Icon }, i) => (
                  <div
                    key={name}
                    className="rounded-2xl border border-slate-800
                      bg-[#101827] p-5"
                  >
                    <Icon size={24} className="mb-4 text-violet-400" />
                    <p className="text-sm text-slate-400">{name}</p>
                    <h3 className="mt-2 text-3xl font-bold">{values[i] ?? '—'}</h3>
                    <p className="mt-2 text-xs text-slate-500">
                      {analysis ? 'Dataset analyzed' : 'Awaiting dataset analysis'}
                    </p>
                  </div>
                ))}
              </section>

              {/* Analysis Workspace */}
              <section className="grid gap-5 xl:grid-cols-3">

                <div className="rounded-2xl border border-slate-800
                  bg-[#101827] p-6 xl:col-span-2">
                  <h3 className="font-semibold">Data Overview</h3>

                  {analysis ? previewTable() : <div className="flex min-h-64 flex-col items-center
                    justify-center text-center">
                    <ChartNoAxesCombined
                      size={48}
                      className="mb-4 text-slate-600"
                    />
                    <p className="font-medium">No dataset analyzed</p>
                    <p className="mt-2 text-sm text-slate-500">
                      Your analytical charts will appear here.
                    </p>
                  </div>}
                </div>

                <div className="rounded-2xl border border-slate-800
                  bg-[#101827] p-6">
                  <h3 className="flex items-center gap-2 font-semibold">
                    <Sparkles size={20} className="text-violet-400" />
                    AI Insights
                  </h3>

                  <p className="mt-6 text-sm leading-relaxed
                    text-slate-400">
                    Connect a dataset to discover patterns,
                    trends and actionable insights.
                  </p>
                </div>
              </section>

              {/* Quick Actions */}
              <section>
                <h3 className="mb-4 text-lg font-semibold">
                  Quick Actions
                </h3>

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  {navigation.slice(2, 6).map(({ name, icon: Icon }) => (
                    <button
                      key={name}
                      onClick={() => navigate(name)}
                      className="flex items-center gap-3 rounded-xl
                        border border-slate-800 bg-[#101827] p-5
                        text-left hover:border-violet-500/50"
                    >
                      <Icon size={22} className="text-violet-400" />
                      <span className="flex-1 text-sm">{name}</span>
                      <ArrowRight size={16} className="text-slate-500" />
                    </button>
                  ))}
                </div>
              </section>
            </>
          ) : activePage === 'Dataset Management' ? (
            <section className="rounded-2xl border border-slate-800
              bg-[#101827] p-8">

              <h2 className="text-2xl font-bold">Upload your dataset</h2>
              <p className="mt-2 text-sm text-slate-400">
                Select a CSV or Excel file to prepare for analysis.
              </p>

              <label className="mt-8 flex cursor-pointer flex-col
                items-center rounded-2xl border-2 border-dashed
                border-slate-700 p-12 hover:border-violet-500">

                <UploadCloud size={48} className="text-violet-400" />

                <span className="mt-4 font-semibold">
                  Click to select a file
                </span>

                <span className="mt-2 text-sm text-slate-500">
                  CSV or XLSX
                </span>

                <input
                  type="file"
                  accept=".csv,.xlsx"
                  className="hidden"
                  disabled={busy}
                  onChange={(event) => {
                    setFile(event.target.files?.[0] ?? null)
                    setAnalysis(null)
                    setActiveDataset(null)
                    event.target.value = ''
                    setError('')
                  }}
                />
              </label>

              {file && (
                <div className="mt-5 rounded-xl border
                  border-slate-700 bg-slate-900 p-4">
                  <p className="font-medium">{file.name}</p>
                  <p className="mt-1 text-sm text-slate-400">
                    {(file.size / 1024).toFixed(2)} KB
                  </p>
                  <p className="mt-2 text-xs text-amber-400">
                    {busy ? 'Uploading and analyzing…' : analysis ? 'Analysis complete' : 'Ready to analyze'}
                  </p>
                </div>
              )}
              <button disabled={!file || busy} onClick={analyzeFile}
                className="mt-5 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold hover:bg-violet-500 disabled:opacity-50">
                {busy ? 'Analyzing…' : 'Analyze Dataset'}
              </button>
              <div className="mt-8 rounded-2xl border border-slate-700 bg-slate-900 p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h3 className="flex items-center gap-2 font-semibold"><Database size={20} className="text-violet-400" /> Saved Datasets{historyLoaded && !historyError && !historyBusy ? ` (${saved.length})` : ''}</h3>
                  <button disabled={historyBusy || busy} onClick={refreshHistory} className="rounded-lg border border-slate-700 px-3 py-2 text-sm disabled:opacity-50">{historyError ? 'Retry' : 'Refresh'}</button>
                </div>
                {historyBusy && <p className="mt-4 text-sm text-slate-400">Loading history…</p>}
                {historyError && (
                  <div role="alert" className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 p-4">
                    <p className="text-sm font-medium text-red-400">
                      Unable to retrieve saved datasets.
                    </p>
                    <p className="mt-2 text-sm text-slate-300">
                      Check the backend connection and retry. Your saved dataset count could not be verified.
                    </p>
                    <p className="mt-2 text-xs text-slate-400">{historyError}</p>
                    {historyLoaded && (
                      <p className="mt-2 text-xs text-amber-400">
                        Showing the last successfully loaded list ({saved.length} datasets).
                      </p>
                    )}
                  </div>
                )}
                {historyLoaded && !historyBusy && !historyError && !saved.length && <p className="mt-4 text-sm text-slate-400">No saved datasets yet.</p>}
                <div className="mt-4 space-y-3">
                  {saved.map(item => <div key={item.dataset_id} className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-700 p-4">
                    <FileText size={24} className="text-violet-400" />
                    <div className="min-w-0 flex-1">
                      <p className="break-all font-medium">{item.filename}</p>
                      <p className="mt-1 text-xs text-slate-400">{item.file_size_bytes.toLocaleString()} bytes · {new Date(item.created_at).toLocaleString()}</p>
                      {activeDataset?.dataset_id === item.dataset_id && <p className="mt-1 text-xs text-emerald-400">Active dataset</p>}
                    </div>
                    <button disabled={busy} onClick={() => restoreDataset(item.dataset_id)} className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold hover:bg-violet-500 disabled:opacity-50">{busy ? 'Please wait…' : 'Load Dataset'}</button>
                  </div>)}
                </div>
              </div>
              {error && <p role="alert" className="mt-4 text-sm text-red-400">{error}</p>}
              {analysis && <div className="mt-8">
                <h3 className="font-semibold text-emerald-400">Dataset analyzed successfully</h3>
                {activeDataset && <p className="mt-2 text-sm text-violet-300">Active dataset: {activeDataset.filename}</p>}
                <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                  {metrics.map(({name}, i) => <div key={name} className="rounded-xl bg-slate-900 p-4">
                    <p className="text-sm text-slate-400">{name}</p>
                    <p className="mt-2 text-2xl font-bold">{values[i]}</p>
                  </div>)}
                </div>
                <p className="mt-4 text-sm text-slate-400">Duplicate rows: {analysis.duplicate_rows}</p>
                <h3 className="mt-6 font-semibold">Dataset Preview</h3>
                {previewTable()}
                <button onClick={() => navigate('Dashboard')} className="mt-6 rounded-xl border border-violet-500 px-5 py-3 text-sm">View Dashboard</button>
              </div>}
            </section>
          ) : activePage === 'Insights & Reports' ? (
            <InsightsPanel
              trained={mlSession?.trained}
              key={activeDataset?.dataset_id || 'none'}
              activeDataset={activeDataset}
              onNavigate={() => navigate('Dataset Management')}
            />
          ) : activePage === 'Predictive Analytics' ? (
            <PredictiveAnalytics
              key={activeDataset?.dataset_id || 'none'}
              activeDataset={activeDataset}
              analysis={analysis}
              session={mlSession}
              setSession={setMlSession}
              onNavigate={() => navigate('Dataset Management')}
            />
          ) : activePage === 'Explainable AI' ? (
            <ExplainableAI
              activeDataset={activeDataset}
              trained={mlSession.trained}
              prediction={mlSession.prediction}
              onNavigate={navigate}
            />
          ) : activePage === 'AI Assistant' ? (
            <AIAssistant
              key={activeDataset?.dataset_id || 'none'}
              activeDataset={activeDataset}
              analysis={analysis}
              onNavigate={() => navigate('Dataset Management')}
            />
          ) : activePage === 'Data Analytics' ? (
  <AnalyticsDashboard activeDataset={activeDataset} />
) : activePage === 'Data Cleaning' ? (
            <CleaningPanel key={activeDataset?.dataset_id || 'none'} dataset={activeDataset} onSaved={refreshHistory} onNavigate={() => navigate('Dataset Management')} />
          ) : (
            <section className="rounded-2xl border border-slate-800
              bg-[#101827] p-8">

              <h2 className="text-2xl font-bold">{activePage}</h2>

              <p className="mt-4 text-slate-400">
                This module will be connected to the Python backend
                during the next development stages.
              </p>

              <button
                onClick={() => navigate('Dashboard')}
                className="mt-6 rounded-xl bg-violet-600
                  px-5 py-3 text-sm hover:bg-violet-500"
              >
                Back to Dashboard
              </button>
            </section>
          )}



          <footer className="border-t border-slate-800 pt-5
            text-xs text-slate-500">
            Astergrid AI · Turn Data Into Decisions.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App