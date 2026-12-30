import { useState } from 'react'
import QuestionCondition from './QuestionCondition.jsx'
import { SlidersHorizontal, ArrowRight } from 'lucide-react'

export default function QuestionBuilder({
  analysis, datasetId, onAsk, disabled = false
}) {
  const [operation, setOperation] = useState('count')
  const [column, setColumn] = useState('')
  const [useCondition, setUseCondition] = useState(false)
  const [condition, setCondition] = useState('')

  const operations = [
    ['count', 'Count records'],
    ['percentage', 'Percentage of records'],
    ['average', 'Average'],
    ['total', 'Total'],
    ['highest', 'Highest value'],
    ['lowest', 'Lowest value'],
    ['distinct', 'Distinct values']
  ]

  const numeric = analysis?.numeric_columns || []
  const categorical = analysis?.categorical_columns || []

  const columns = [...new Set(
    operation === 'distinct'
      ? [...numeric, ...categorical]
      : numeric
  )].filter(name =>
    typeof name === 'string' &&
    name.trim() &&
    name.length <= 100 &&
    !/[\r\n?!]/.test(name)
  )

  const selected = columns.includes(column)
    ? column
    : ''

  const needsColumn = !['count', 'percentage'].includes(operation)
  const conditional = operation === 'percentage' || (
    useCondition && operation !== 'distinct'
  )

  let question = ''

  if ((!needsColumn || selected) && (!conditional || condition)) {
    if (operation === 'count') {
      question = conditional
        ? `How many records have ${condition}?`
        : 'How many rows are in the dataset?'
    } else if (operation === 'percentage') {
      question = `What percentage of records have ${condition}?`
    } else if (operation === 'distinct') {
      question = `How many distinct ${selected} values are there?`
    } else if (conditional) {
      const metric = {
        highest: 'maximum',
        lowest: 'minimum'
      }[operation] || operation

      question = `${metric} ${selected} where ${condition}?`
    } else {
      question = `What is the ${operation} ${selected}?`
    }
  }

  if (!analysis) return null

  return (
    <details className="border-t border-slate-800 px-5 py-3">
      <summary className="cursor-pointer text-sm font-medium text-violet-300">
        <SlidersHorizontal size={16} className="mr-2 inline"/>
        Build Your Question
      </summary>

      <div className="mt-4 space-y-4">
        <p className="text-xs text-slate-400">
          Select an analysis and column without typing a question.
        </p>

        <div className="grid gap-3 sm:grid-cols-2">
          <label className="space-y-2 text-sm">
            <span>Analysis type</span>
            <select
              value={operation}
              disabled={disabled}
              onChange={event => {
                setOperation(event.target.value)
                setColumn('')
                setCondition('')
                setUseCondition(false)
              }}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 p-3">
              {operations.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          {needsColumn && (
            <label className="space-y-2 text-sm">
              <span>Dataset column</span>
              <select
                value={selected}
                disabled={disabled}
                onChange={event => setColumn(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 p-3">
                <option value="">Select a column</option>
                {columns.map(name => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>

        {operation !== 'distinct' &&
          operation !== 'percentage' && (
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={useCondition}
              disabled={disabled}
              onChange={event => {
                setUseCondition(event.target.checked)
                setCondition('')
              }}
            />
            Add a filter condition
          </label>
        )}

        {conditional && (
          <QuestionCondition
            key={`${datasetId}-${operation}`}
            datasetId={datasetId}
            onChange={setCondition}
            disabled={disabled}
          />
        )}

        {question && (
          <div className="rounded-lg border border-slate-700 p-3">
            <p className="text-xs text-slate-400">
              Generated question
            </p>
            <p className="mt-2 break-words text-sm">
              {question}
            </p>
          </div>
        )}

        <button
          type="button"
          disabled={disabled || !question}
          onClick={() => onAsk(question)}
          className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-3 text-sm font-medium hover:bg-violet-500 disabled:opacity-40">
          Analyze
          <ArrowRight size={16}/>
        </button>
      </div>
    </details>
  )
}
