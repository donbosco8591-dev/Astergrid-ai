import { useState, useEffect, useRef } from 'react'
import { BookOpen, Save, Search, Loader2 } from 'lucide-react'

export default function ColumnMeanings({
  datasetId, analysis, disabled = false
}) {
  const [opened, setOpened] = useState(false)
  const [meanings, setMeanings] = useState({})
  const [saved, setSaved] = useState({})
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [retry, setRetry] = useState(0)
  const saveController = useRef(null)

  const columns = [...new Set(
    (analysis?.column_details || [])
      .map(item => item.name)
      .filter(name => typeof name === 'string')
  )]

  const endpoint =
    `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(datasetId)}/column-meanings`

  useEffect(() => {
    if (!opened || !datasetId || ready) return

    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 30000)
    let active = true

    setLoading(true)
    setError('')

    async function load() {
      try {
        const response = await fetch(endpoint, {
          signal: controller.signal
        })

        const data = await response.json()

        if (!response.ok) {
          throw new Error(
            typeof data.detail === 'string'
              ? data.detail : 'Unable to load meanings.'
          )
        }

        if (data.dataset_id !== datasetId ||
            !data.meanings ||
            typeof data.meanings !== 'object' ||
            Array.isArray(data.meanings)) {
          throw new Error('Invalid dataset response.')
        }

        if (active) {
          setMeanings(data.meanings)
          setSaved(data.meanings)
          setReady(true)
        }
      } catch (err) {
        if (active) {
          setError(err.name === 'AbortError'
            ? 'Loading timed out. Please retry.'
            : err.message)
        }
      } finally {
        clearTimeout(timer)
        if (active) setLoading(false)
      }
    }

    load()

    return () => {
      active = false
      clearTimeout(timer)
      controller.abort()
    }
  }, [opened, datasetId, endpoint, ready, retry])

  useEffect(() => {
    return () => saveController.current?.abort()
  }, [])

  const visibleColumns = columns.filter(column =>
    column.toLowerCase().includes(search.toLowerCase()) ||
    (Object.hasOwn(meanings, column) ? meanings[column] : '')
      .toLowerCase().includes(search.toLowerCase())
  )

  const dirty =
    JSON.stringify(meanings) !== JSON.stringify(saved)

  function reloadMeanings() {
    if (saving || loading || disabled ||
        saveController.current) return

    if (dirty && !window.confirm(
      'Reload saved meanings? Unsaved changes will be discarded if loading succeeds.'
    )) return

    setError('')
    setSuccess('')
    setReady(false)
    setRetry(value => value + 1)
  }

  async function saveMeanings() {
    if (!ready || saving || disabled || saveController.current) return

    const controller = new AbortController()
    saveController.current = controller
    const timer = setTimeout(() => controller.abort(), 30000)

    setSaving(true)
    setError('')
    setSuccess('')

    try {
      const cleaned = Object.fromEntries(
        Object.entries(meanings)
          .map(([column, meaning]) => [column, meaning.trim()])
          .filter(([, meaning]) => meaning.length > 0)
      )

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ meanings: cleaned }),
        signal: controller.signal
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail : 'Unable to save column meanings.'
        )
      }

      if (data.dataset_id !== datasetId ||
          !data.meanings ||
          typeof data.meanings !== 'object' ||
          Array.isArray(data.meanings)) {
        throw new Error('Invalid dataset response.')
      }

      setMeanings(data.meanings)
      setSaved(data.meanings)
      setSuccess('Column meanings saved successfully.')
    } catch (err) {
      setError(err.name === 'AbortError'
        ? 'Save confirmation timed out. The server may have saved your changes. Use Reload Saved Meanings to verify.'
        : `${err.message} If the save status is uncertain, reload saved meanings to verify.`)
    } finally {
      clearTimeout(timer)
      saveController.current = null
      setSaving(false)
    }
  }

  return (
    <details
      className="border-t border-slate-800 px-5 py-3"
      onToggle={event => setOpened(event.currentTarget.open)}
    >
      <summary className="cursor-pointer text-sm font-medium
        text-violet-300">
        <BookOpen size={16} className="mr-2 inline"/>
        Column Meanings ({Object.keys(saved).length})
      </summary>

      <div className="mt-3 space-y-3">
        <p className="text-xs text-slate-400">
          Define friendly names for technical dataset columns.
          Your original dataset remains unchanged.
        </p>

        {loading && (
          <p role="status" className="text-sm text-slate-400">
            <Loader2 size={16} className="mr-2 inline animate-spin"/>
            Loading column meanings...
          </p>
        )}

        {error && (
          <div role="alert" className="rounded-lg border
            border-amber-500/30 p-3 text-xs text-amber-300">
            {error}
            {!ready && !loading && (
              <button type="button"
                className="ml-3 underline"
                onClick={() => setRetry(value => value + 1)}>
                Retry
              </button>
            )}
          </div>
        )}

        {ready && (
          <>
            <div className="flex items-center gap-2 rounded-lg
              border border-slate-700 px-3">
              <Search size={16} className="text-slate-400"/>
              <input
                aria-label="Search dataset columns"
                value={search}
                onChange={event => setSearch(event.target.value)}
                placeholder="Search columns..."
                className="w-full bg-transparent py-2 text-sm
                  outline-none"
              />
            </div>

            <div className="max-h-64 space-y-2 overflow-y-auto">
              {visibleColumns.map(column => (
                <label key={column}
                  className="grid gap-2 rounded-lg border
                    border-slate-800 p-3 sm:grid-cols-2
                    sm:items-center">
                  <span className="break-all text-xs
                    text-slate-300">{column}</span>
                  <input
                    value={Object.hasOwn(meanings, column)
                      ? meanings[column] : ''}
                    maxLength={80}
                    disabled={saving || disabled}
                    placeholder="Optional meaning"
                    onChange={event => {
                      setMeanings(previous => ({
                        ...previous,
                        [column]: event.target.value
                      }))
                      setSuccess('')
                      setError('')
                    }}
                    className="min-w-0 rounded-lg border
                      border-slate-700 bg-[#080D19] p-2
                      text-xs outline-none
                      focus:border-violet-500"
                  />
                </label>
              ))}

              {!visibleColumns.length && (
                <p className="text-xs text-slate-400">
                  No matching columns.
                </p>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              <button type="button"
                disabled={!dirty || saving || disabled}
                onClick={saveMeanings}
                className="rounded-lg bg-violet-600 px-4
                  py-2 text-xs font-medium disabled:opacity-40">
                <Save size={15} className="mr-2 inline"/>
                {saving ? 'Saving...' : 'Save Column Meanings'}
              </button>

              <button type="button"
                disabled={!dirty || saving || disabled}
                onClick={() => {
                  setMeanings({ ...saved })
                  setError('')
                  setSuccess('')
                }}
                className="rounded-lg border border-slate-600
                  px-4 py-2 text-xs disabled:opacity-40">
                Reset Changes
              </button>

              <button type="button"
                disabled={saving || loading || disabled}
                onClick={reloadMeanings}
                className="rounded-lg border border-slate-600
                  px-4 py-2 text-xs disabled:opacity-40">
                Reload Saved Meanings
              </button>
            </div>

            {success && (
              <p role="status" className="text-xs text-emerald-400">
                {success}
              </p>
            )}

            <p className="text-xs text-slate-500">
              Clear a meaning and save to remove it.
              Use 2 to 80 English letters, numbers, spaces,
              underscores or hyphens.
            </p>

            <div className="rounded-lg border
              border-violet-500/20 bg-violet-500/5
              p-3 space-y-2">

              <p className="text-xs font-medium text-violet-300">
                Ask questions using your saved meanings
              </p>

              <p className="text-xs text-slate-400">
                For example, if age means Customer age
                and y means Subscription status:
              </p>

              <ul className="list-disc pl-4 space-y-1
                text-xs text-slate-300">
                <li>What is the average customer age?</li>
                <li>How many records have customer age greater than 50?</li>
                <li>Average customer age where subscription status equal to yes</li>
              </ul>

              <p className="text-xs text-slate-400">
                Supported: average, total, minimum, maximum,
                distinct counts and single-condition calculations.
                Use clear, descriptive meanings.
              </p>

              <p className="text-xs text-slate-500">
                Multiple-condition and date-based custom meaning
                questions are not currently supported.
                Use original column names for other question formats.
                Meanings apply only to this dataset.
              </p>

            </div>
          </>
        )}
      </div>
    </details>
  )
}
