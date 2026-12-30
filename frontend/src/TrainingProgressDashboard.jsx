import { useEffect, useState } from 'react'
import { Activity, Clock, Loader2 } from 'lucide-react'

export default function TrainingProgressDashboard({ datasetId, jobId, summary }) {
  const [progress, setProgress] = useState(null)
  const [connectionError, setConnectionError] = useState(false)
  const [cancelBusy, setCancelBusy] = useState(false)
  const [cancelPending, setCancelPending] = useState(false)
  const [cancelError, setCancelError] = useState('')

  useEffect(() => {
    let active = true
    let terminal = false
    let timer
    const controller = new AbortController()

    setProgress(null)
    setConnectionError(false)

    if (summary?.job_id === jobId) {
      setProgress(summary)
      return
    }

    async function poll() {
      try {
        const response = await fetch(
          `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(datasetId)}/ml/progress`,
          { signal: controller.signal, cache: 'no-store' }
        )

        if (!response.ok) throw new Error('Progress unavailable')

        const data = await response.json()

        if (active) {
          if (data.job_id === jobId) {
            setProgress(data)
            terminal = ['completed', 'failed', 'cancelled']
              .includes(data.status)
          }
          setConnectionError(false)
        }
      } catch (error) {
        if (active) setConnectionError(true)
      } finally {
        if (active && !terminal) timer = setTimeout(poll, 1000)
      }
    }

    poll()

    return () => {
      active = false
      clearTimeout(timer)
      controller.abort()
    }
  }, [datasetId, jobId, summary])

  async function cancelTraining() {
    setCancelBusy(true)
    setCancelError('')

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(datasetId)}/ml/cancel/${encodeURIComponent(jobId)}`,
        { method: 'POST' }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Cancellation failed.')
      }

      setCancelPending(true)
    } catch (error) {
      setCancelError(error.message)
    } finally {
      setCancelBusy(false)
    }
  }

  const running = progress?.status === 'running'
  const completed = progress?.status === 'completed'
  const seconds = Math.floor(progress?.elapsed_seconds || 0)

  const elapsed =
    String(Math.floor(seconds / 60)).padStart(2, '0')
    + ':' + String(seconds % 60).padStart(2, '0')

  const percent = progress?.total_models
    ? Math.min(100, progress.completed_models / progress.total_models * 100)
    : 0

  return (
    <div className="mt-5 rounded-2xl border border-violet-500/30 bg-slate-900 p-5">
      <div className="flex items-center gap-3">
        <Activity className="text-violet-400"/>
        <h3 className="font-semibold">Live Training Progress</h3>
        {completed ? (
          <span className="ml-auto text-sm text-emerald-400">
            Completed
          </span>
        ) : (
          <Loader2 className="ml-auto animate-spin text-violet-400" size={18}/>
        )}
      </div>

      {connectionError ? (
        <p className="mt-4 text-sm text-amber-400">
          Progress connection interrupted. Reconnecting...
        </p>
      ) : completed ? (
        <div className="mt-4 space-y-3">
          <p className="font-semibold text-emerald-400">
            Training completed successfully
          </p>
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-800/60 p-4">
              <p className="text-xs text-slate-400">Models evaluated</p>
              <p className="mt-2 text-xl font-semibold">
                {progress.completed_models} / {progress.total_models}
              </p>
            </div>
            <div className="rounded-xl bg-slate-800/60 p-4">
              <p className="text-xs text-slate-400">Total training time</p>
              <p className="mt-2 text-xl font-semibold">
                {progress.elapsed_seconds} sec
              </p>
            </div>
          </div>
          <div className="h-2 rounded-full bg-emerald-500"/>
          <p className="text-sm text-slate-400">
            Selected model: {progress.current_model}
          </p>
        </div>
      ) : !running ? (
        <p className="mt-4 text-sm text-slate-400">
          Waiting for active training status...
        </p>
      ) : (
        <>
          <p className="mt-4 text-sm text-violet-300">
            {progress.stage}
          </p>

          <h4 className="mt-2 text-lg font-semibold">
            {progress.current_model || 'Preparing training'}
          </h4>

          <div className="mt-5 flex justify-between text-xs text-slate-400">
            <span>Candidate models evaluated</span>
            <span>{progress.completed_models} / {progress.total_models || '...'}</span>
          </div>

          <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-violet-500 transition-all duration-500"
              style={{ width: `${percent}%` }}
            />
          </div>

          <div className="mt-5 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-800/60 p-4">
              <p className="text-xs text-slate-400">Current model folds</p>
              <p className="mt-2 text-xl font-semibold">
                {progress.total_folds
                  ? `${progress.completed_folds} / ${progress.total_folds}`
                  : 'Not applicable'}
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/60 p-4">
              <p className="flex items-center gap-2 text-xs text-slate-400">
                <Clock size={14}/> Elapsed time
              </p>
              <p className="mt-2 text-xl font-semibold">{elapsed}</p>
            </div>
          </div>

          <p className="mt-4 text-xs text-slate-500">
            Model evaluation progress is not total training completion.
            Final fitting, evaluation and explainability may take additional time.
          </p>

          <button
            type="button"
            onClick={cancelTraining}
            disabled={
              cancelBusy ||
              cancelPending ||
              progress.cancel_requested ||
              !progress.cancellable ||
              connectionError
            }
            className="mt-4 w-full rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm font-semibold text-red-300 hover:bg-red-500/20 disabled:opacity-50"
          >
            {cancelPending || progress.cancel_requested
              ? 'Cancellation requested...'
              : cancelBusy
                ? 'Requesting cancellation...'
                : !progress.cancellable
                  ? 'Finalizing model — cancellation unavailable'
                  : 'Cancel Training'}
          </button>

          {(cancelPending || progress.cancel_requested) && (
            <p role="status" className="mt-3 text-xs text-amber-400">
              Waiting for the next safe checkpoint.
              Please keep this page open.
            </p>
          )}

          {cancelError && (
            <p role="alert" className="mt-3 text-xs text-red-400">
              {cancelError}
            </p>
          )}
        </>
      )}
    </div>
  )
}
