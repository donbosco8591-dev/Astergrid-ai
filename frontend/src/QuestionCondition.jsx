import { useState, useEffect } from 'react'

export default function QuestionCondition({
  datasetId, onChange, disabled = false
}) {
  const [options, setOptions] = useState([])
  const [column, setColumn] = useState('')
  const [operator, setOperator] = useState('equal to')
  const [value, setValue] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    setOptions([])
    setColumn('')
    setValue('')
    setOperator('equal to')
    setError('')
    setLoading(true)

    let timedOut = false

    const timeout = setTimeout(() => {
      timedOut = true
      controller.abort()
      setError('Loading timed out. Disable and enable the filter to retry.')
      setLoading(false)
    }, 30000)

    async function loadOptions() {
      try {
        const response = await fetch(
          `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(datasetId)}/filter-options`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Unable to load filter options.')
        }

        const data = await response.json()

        if (data.dataset_id !== datasetId ||
            !Array.isArray(data.options)) {
          throw new Error('Invalid filter options.')
        }

        const usable = data.options.filter(item =>
          ['numeric', 'categorical'].includes(item.type) &&
          typeof item.column === 'string' &&
          item.column.trim() &&
          item.column.length <= 100 &&
          !/[\r\n?!]/.test(item.column)
        )

        if (!controller.signal.aborted) {
          setOptions(usable)
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message)
        }
      } finally {
        clearTimeout(timeout)
        if (!controller.signal.aborted && !timedOut) {
          setLoading(false)
        }
      }
    }

    if (datasetId) loadOptions()
    else {
      clearTimeout(timeout)
      setLoading(false)
    }

    return () => {
      clearTimeout(timeout)
      controller.abort()
    }
  }, [datasetId])

  const selected = options.find(
    item => item.column === column
  )

  const numeric = selected?.type === 'numeric'

  const operators = numeric
    ? [
        'equal to',
        'greater than',
        'less than',
        'at least',
        'at most',
        'not equal to'
      ]
    : ['equal to']

  const categories = selected?.type === 'categorical'
    ? (selected.values || []).filter(item =>
        typeof item === 'string' &&
        item.trim() &&
        item === item.trim() &&
        item.length <= 100 &&
        !/[\r\n?!'"]/.test(item) &&
        !/\s+and\s+/i.test(item) &&
        !/\s{2,}/.test(item) &&
        !item.endsWith('.')
      )
    : []

  const validValue = numeric
    ? /^-?\d+(?:\.\d+)?$/.test(value) &&
      Number.isFinite(Number(value))
    : categories.includes(value)

  const condition = selected &&
    operators.includes(operator) &&
    validValue &&
    !loading &&
    !error
      ? `${column} ${operator} ${value}`
      : ''

  useEffect(() => {
    onChange(condition)
  }, [condition, onChange])

  const inputClass = 'w-full rounded-lg border border-slate-700 bg-slate-900 p-3 text-sm'

  return (
    <div className="space-y-3 rounded-xl border border-slate-700 p-4">

      <p className="text-sm font-medium">
        Filter condition
      </p>

      {loading ? (
        <p className="text-xs text-slate-400">
          Loading dataset values...
        </p>
      ) : error ? (
        <p role="alert" className="text-sm text-amber-300">
          {error}
        </p>
      ) : (
        <>
          <label className="block space-y-2 text-sm">
            <span>Filter column</span>
            <select
              className={inputClass}
              value={column}
              disabled={disabled}
              onChange={event => {
                setColumn(event.target.value)
                setOperator('equal to')
                setValue('')
              }}>
              <option value="">Select a column</option>
              {options.map(item => (
                <option key={item.column} value={item.column}>
                  {item.column}
                </option>
              ))}
            </select>
          </label>

          {selected && (
            <div className="grid gap-3 sm:grid-cols-2">

              <label className="space-y-2 text-sm">
                <span>Condition</span>
                <select
                  className={inputClass}
                  value={operator}
                  disabled={disabled}
                  onChange={event => setOperator(event.target.value)}>
                  {operators.map(item => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </label>

              <label className="space-y-2 text-sm">
                <span>Value</span>

                {numeric ? (
                  <input
                    className={inputClass}
                    type="number"
                    step="any"
                    value={value}
                    disabled={disabled}
                    onChange={event => setValue(event.target.value)}
                    placeholder="Enter a number"
                  />
                ) : (
                  <select
                    className={inputClass}
                    value={value}
                    disabled={disabled}
                    onChange={event => setValue(event.target.value)}>
                    <option value="">Select a value</option>
                    {categories.map(item => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                )}
              </label>
            </div>
          )}

          {numeric && (
            <p className="text-xs text-slate-400">
              Dataset range: {selected.minimum} to {selected.maximum}
            </p>
          )}

          {!options.length && (
            <p className="text-xs text-slate-400">
              No supported filter columns available.
            </p>
          )}
        </>
      )}
    </div>
  )
}
