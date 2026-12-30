import { useEffect, useRef, useState } from 'react'
import { Archive, RotateCw } from 'lucide-react'

const base = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  .replace(/\/+$/, '').replace(/\/api$/, '')

async function read(id, model, signal) {
  const url = base + '/api/dataset/' + encodeURIComponent(id) + '/ml/saved' +
    (model ? '/' + encodeURIComponent(model) : '')
  const res = await fetch(url, { signal, cache: 'no-store' })
  const result = await res.json()
  if (!res.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Unable to load models.')
  if (String(result.dataset_id) !== String(id)) throw new Error('The selected dataset changed. Try again.')
  if (model) {
    if (result.model_id !== model || !Array.isArray(result.report?.features) || !result.report.target) {
      throw new Error('Model details unavailable. Please train again.')
    }
  } else if (!Array.isArray(result.models)) throw new Error('Cannot read model history.')
  return result
}

function friendly(error) {
  return error instanceof TypeError || error instanceof SyntaxError
    ? 'Could not reach saved models. Check your connection and retry.'
    : error.message
}

export default function SavedModels({datasetId, currentId, busy, setBusy, onRestore}) {
  const [history, setHistory] = useState(null)
  const [selected, select] = useState('')
  const [error, showError] = useState('')
  const [refresh, reload] = useState(0)
  const activeRequest = useRef(null)
  const status = history?.id === datasetId ? history : null
  const list = status?.models ?? []
  const selectedModel = list.find(m => m.model_id === selected)

  useEffect(() => () => {
    activeRequest.current?.abort()
    activeRequest.current = null
  }, [datasetId])

  useEffect(() => {
    if (!datasetId) return
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 20000)
    let active = true
    read(datasetId, '', controller.signal).then(({models}) => {
      if (!active) return
      setHistory({id:datasetId,models})
      select(prev => [currentId,prev].find(mid => models.some(m => m.model_id === mid && m.compatible)) ||
        models.find(m => m.compatible)?.model_id || '')
    }).catch(e => {
      if (active) setHistory({id:datasetId,models:[],error:controller.signal.aborted ? 'History timed out. Try refreshing.' : friendly(e)})
    }).finally(() => clearTimeout(timer))
    return () => {active=false; clearTimeout(timer); controller.abort()}
  }, [datasetId, currentId, refresh])

  async function restore() {
    if (busy || !selectedModel?.compatible || activeRequest.current) return
    const control = new AbortController()
    activeRequest.current = control
    const timer = setTimeout(() => control.abort(), 90000)
    setBusy('restore')
    showError('')
    try {
      const result = await read(datasetId, selected, control.signal)
      if (activeRequest.current === control && !control.signal.aborted) onRestore(result)
    } catch (e) {
      if (activeRequest.current === control) showError(control.signal.aborted ? 'Loading took too long. Try again.' : friendly(e))
    } finally {
      clearTimeout(timer)
      if (activeRequest.current === control) {
        activeRequest.current = null
        setBusy('')
      }
    }
  }
  if (!datasetId) return null
  return <section aria-label="Saved models" className="rounded-2xl border border-slate-800 bg-[#101827] p-5 sm:p-6">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h3 className="flex items-center gap-2 text-lg font-semibold">
        <Archive className="text-violet-400" size={20}/> Saved models
        {status && !status.error && <span className="text-sm font-normal text-slate-400">({list.length})</span>}
      </h3>
      <button type="button" onClick={() => {showError('');setHistory(null);reload(n=>n+1)}}
        disabled={!!busy} className="flex items-center gap-2 rounded-lg px-2 py-1 text-sm text-violet-300 hover:bg-slate-800 disabled:opacity-50">
        <RotateCw size={14}/> Refresh
      </button>
    </div>
    {!status && <p className="mt-3 text-sm text-slate-400" role="status">Checking this dataset…</p>}
    {status && !status.error && !list.length && <p className="mt-3 text-sm text-slate-400">
      Train a model below to save it on this computer. Open the same saved dataset to use it again.
    </p>}
    {list.length > 0 && <>
      <div className="mt-4 flex flex-col gap-3 md:flex-row">
        <select aria-label="Saved training run" disabled={!!busy} value={selected}
          onChange={e=>{select(e.target.value);showError('')}}
          className="w-full min-w-0 flex-1 rounded-xl border border-slate-700 bg-slate-900 px-3 py-3 text-sm">
          {!selected && <option value="">Choose a model</option>}
          {list.map(m=><option key={m.model_id} value={m.model_id} disabled={!m.compatible}>
            {m.best_model} · {m.target} · {new Date(m.created_at).toLocaleString('en-IN')} {m.compatible ? '' : '· Retrain required'}
          </option>)}
        </select>
        <button type="button" disabled={!!busy || !selectedModel?.compatible || selected === currentId}
          onClick={restore} className="rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold hover:bg-violet-500 disabled:opacity-60">
          {busy === 'restore' ? 'Loading…' : currentId && selected === currentId ? 'Model active' : 'Load model'}
        </button>
      </div>
      {selectedModel && <p role="status" className="mt-3 text-xs text-slate-400">
        {selectedModel.problem_type} · {Math.max(1, Math.ceil(selectedModel.size_bytes/1024)).toLocaleString('en-IN')} KB
        {selected === currentId ? ' · Saved locally and ready for predictions' : ' · Stored on this computer'}
      </p>}
      {!selectedModel && <p className="mt-3 text-sm text-amber-300">The ML environment changed. Retrain the model to use it here.</p>}
    </>}
    {(error || status?.error) && <p role="alert" className="mt-3 text-sm text-rose-300">{error || status.error}</p>}
  </section>
}
