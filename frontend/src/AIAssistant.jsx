import ColumnMeanings from './ColumnMeanings.jsx'
import QuestionBuilder from './QuestionBuilder.jsx'
import { buildQuestionSuggestions } from './questionSuggestions.js'
import { useState, useRef, useEffect } from 'react'
import {
  Bot, Sparkles, Database, Send, Calculator,
  ShieldCheck, Clock, Code2, Trash2,
  Loader2, CircleAlert, ArrowRight, User
} from 'lucide-react'

function formatValue(value) {
  if (value === null || value === undefined) {
    return 'No value available'
  }
  if (typeof value === 'number') {
    return value.toLocaleString('en-IN', {
      maximumFractionDigits: 6
    })
  }
  return String(value)
}

function AnswerCard({ answer }) {
  const deterministic = answer.method === 'deterministic'
  const scalar = answer.rows.length === 1 &&
    answer.columns.length === 1

  return (
    <div className="space-y-4">

      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full px-3 py-1 text-xs ${
          deterministic
            ? 'bg-emerald-500/10 text-emerald-400'
            : 'bg-amber-500/10 text-amber-300'
        }`}>
          {deterministic
            ? 'Rule-based calculation'
            : 'AI-generated query · Unverified'}
        </span>
      </div>

      {scalar ? (
        <div className="rounded-xl border border-violet-500/20
          bg-violet-500/5 p-5">
          <p className="text-sm text-slate-400">
            {answer.columns[0].replaceAll('_', ' ')}
          </p>
          <p className="mt-2 break-all text-3xl font-bold
            text-violet-300">
            {formatValue(answer.rows[0][0])}
          </p>
        </div>
      ) : answer.rows.length ? (
        <div className="overflow-x-auto rounded-xl
          border border-slate-700">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-800">
              <tr>
                {answer.columns.map((column, i) => (
                  <th key={i} className="whitespace-nowrap p-3">
                    {column.replaceAll('_', ' ')}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {answer.rows.map((row, i) => (
                <tr key={i} className="border-t border-slate-800">
                  {row.map((value, j) => (
                    <td key={j} className="whitespace-nowrap p-3">
                      {formatValue(value)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-slate-400">
          No matching records found.
        </p>
      )}

      {answer.truncated && (
        <p className="text-xs text-amber-300">
          Showing only the first {answer.returned_rows} result rows.
        </p>
      )}

      {!deterministic && (
        <p className="rounded-lg bg-amber-500/5 p-3
          text-xs text-amber-300">
          AI-generated calculations may misunderstand your
          question. Review the SQL evidence before using
          this result.
        </p>
      )}

      <div className="flex flex-wrap gap-4 text-xs text-slate-400">
        <span className="flex items-center gap-2">
          <Database size={14}/>
          {answer.dataset_records.toLocaleString()} dataset records
        </span>
        <span className="flex items-center gap-2">
          <Clock size={14}/>
          {answer.total_time_ms.toFixed(2)} ms engine time
        </span>
      </div>

      <details className="rounded-xl border border-slate-700 p-3">
        <summary className="cursor-pointer text-sm text-violet-300">
          <Code2 size={16} className="mr-2 inline"/>
          {answer.calculation_engine === 'pandas'
            ? 'View Calculation Evidence'
            : 'View SQL Evidence'}
        </summary>
        <pre className="mt-3 overflow-x-auto whitespace-pre-wrap
          break-all rounded-lg bg-[#080D19] p-3 text-xs
          text-slate-300">
          {answer.calculation_engine === 'pandas'
            ? answer.calculation_evidence
            : answer.query}
        </pre>
      </details>

      {answer.tie_policy && (
        <p className="text-xs text-slate-400">
          Tie handling: {answer.tie_policy}
        </p>
      )}

    </div>
  )
}

export default function AIAssistant({
  activeDataset, analysis, onNavigate
}) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const pending = useRef(false)
  const bottom = useRef(null)
  const controller = useRef(null)

  useEffect(() => {
    return () => controller.current?.abort()
  }, [])

  useEffect(() => {
    const chat = bottom.current?.parentElement

    if (chat && messages.length > 0) {
      chat.scrollTo({
        top: chat.scrollHeight,
        behavior: 'smooth'
      })
    }
  }, [messages, loading])

  const suggestions = buildQuestionSuggestions(analysis)

  async function ask(text) {
    const value = text.trim()

    if (!value || pending.current || !activeDataset) return

    pending.current = true
    setLoading(true)
    setQuestion('')
    setMessages(old => [...old, {
      role: 'user', text: value
    }])

    const abort = new AbortController()
    controller.current = abort

    const timeout = setTimeout(() => abort.abort(), 120000)

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(activeDataset.dataset_id)}/ask`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: value }),
          signal: abort.signal
        }
      )

      const data = await response.json()

      if (!response.ok || !data.answer) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Unable to answer this question.'
        )
      }

      setMessages(old => [...old, {
        role: 'assistant',
        answer: data.answer
      }])

    } catch (error) {
      setMessages(old => [...old, {
        role: 'assistant',
        originalQuestion: value,
        datasetId: activeDataset.dataset_id,
        error: error.name === 'AbortError'
          ? 'Request timed out. Please try again.'
          : error.message || 'Unable to connect to the backend.'
      }])
    } finally {
      clearTimeout(timeout)
      pending.current = false
      setLoading(false)
    }
  }

  if (!activeDataset?.dataset_id) {
    return (
      <section className="rounded-2xl border border-slate-800
        bg-[#101827] p-12 text-center">
        <Bot size={56} className="mx-auto text-violet-400"/>
        <h2 className="mt-5 text-2xl font-bold">
          AI Assistant
        </h2>
        <p className="mt-3 text-slate-400">
          Upload or load a dataset to start asking questions.
        </p>
        <button onClick={onNavigate}
          className="mt-6 inline-flex items-center gap-2
          rounded-xl bg-violet-600 px-5 py-3">
          Dataset Management <ArrowRight size={18}/>
        </button>
      </section>
    )
  }

  return (
    <div className="space-y-5">

      <section className="rounded-2xl border border-violet-500/20
        bg-gradient-to-br from-[#17152F] to-[#101827] p-6">

        <div className="flex flex-wrap items-center gap-4">
          <div className="rounded-2xl bg-violet-500/15 p-4">
            <Bot size={32} className="text-violet-400"/>
          </div>

          <div className="flex-1">
            <h2 className="text-2xl font-bold">
              Astergrid AI Assistant
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Turn your questions into data-driven answers.
            </p>
          </div>

          <button disabled={loading}
            onClick={() => setMessages([])}
            className="flex items-center gap-2 rounded-xl
            border border-slate-700 px-4 py-2 text-sm
            text-slate-300 hover:bg-slate-800 disabled:opacity-40">
            <Trash2 size={16}/> Clear Chat
          </button>
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-3
          rounded-xl border border-slate-800 bg-[#080D19] p-4">
          <Database size={20} className="text-violet-400"/>
          <span className="min-w-0 flex-1 break-all text-sm">
            {activeDataset.filename}
          </span>
          <span className="text-xs text-emerald-400">
            Active dataset
          </span>
        </div>

        <p className="mt-3 text-xs text-slate-400">
          Uses the full selected dataset. Dashboard filters
          are not applied to this assistant.
        </p>
      </section>

      <section className="rounded-2xl border border-slate-800
        bg-[#101827]">

        <div className="min-h-[380px] max-h-[600px]
          space-y-6 overflow-y-auto p-5 sm:p-8">

          {!messages.length && (
            <div className="py-6 text-center">
              <Sparkles size={44}
                className="mx-auto text-violet-400"/>
              <h3 className="mt-5 text-2xl font-semibold">
                What would you like to analyze?
              </h3>
              <p className="mt-2 text-sm text-slate-400">
                Ask a question or choose a suggestion below.
              </p>

              <div className="mx-auto mt-8 grid max-w-3xl
                gap-3 sm:grid-cols-2">
                {suggestions.map(text => (
                  <button key={text}
                    disabled={loading}
                    onClick={() => ask(text)}
                    className="flex items-center gap-3 rounded-xl
                    border border-slate-700 bg-slate-900 p-4
                    text-left text-sm hover:border-violet-500">
                    <Calculator size={20}
                      className="shrink-0 text-violet-400"/>
                    {text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, i) => (
            <div key={i} className={`flex items-start gap-3 ${
              message.role === 'user' ? 'justify-end' : ''
            }`}>

              {message.role === 'user' ? (
                <>
                  <div className="max-w-[85%] whitespace-pre-wrap
                    break-words rounded-2xl bg-violet-600/20
                    px-5 py-4 text-sm">
                    {message.text}
                  </div>
                  <User size={22} className="shrink-0 text-violet-300"/>
                </>
              ) : (
                <>
                  <div className="shrink-0 rounded-xl
                    bg-violet-500/10 p-2">
                    <Bot size={22} className="text-violet-400"/>
                  </div>

                  <div className="min-w-0 flex-1 rounded-2xl
                    border border-slate-800 bg-[#0F1626] p-4">
                    <p className="mb-4 text-sm font-semibold">
                      Astergrid AI
                    </p>

                    {typeof message.error === 'string' && message.error.startsWith('Please clarify. ') ? (
                        <div role="status" className="rounded-xl border border-slate-600 p-4 text-sm break-words">
                          <p className="font-semibold">One more detail</p>
                          <p className="mt-2">{message.error.slice('Please clarify. '.length)}</p>
                          {message.error ===
                            'Please clarify. Does each row represent one complete order? No order identifier was detected.' &&
                            message.datasetId === activeDataset.dataset_id &&
                            message.originalQuestion &&
                            i === messages.length - 1 &&
                            !/each row represents one (?:complete )?order[.!]?$/i.test(
                              message.originalQuestion
                            ) && (
                              <button
                                type="button"
                                disabled={loading || !!question.trim()}
                                className="mt-3 mr-3 rounded-lg
                                  bg-violet-600 px-4 py-2
                                  text-sm font-semibold text-white
                                  hover:bg-violet-500
                                  disabled:cursor-not-allowed
                                  disabled:opacity-50"
                                onClick={() => {
                                  if (
                                    loading ||
                                    pending.current ||
                                    question.trim() ||
                                    message.datasetId !== activeDataset.dataset_id
                                  ) return

                                  const original = message.originalQuestion
                                    .trim()
                                    .replace(/[?.!]+$/, '')

                                  ask(
                                    original +
                                    '? Each row represents one complete order.'
                                  )
                                }}
                              >
                                Yes, count each row
                              </button>
                            )}

                          {messages[i - 1]?.role === 'user' && (
                            <button type="button"
                              disabled={loading || !!question.trim()}
                              className="mt-3 rounded-lg border border-slate-500 px-3 py-2 font-medium disabled:opacity-50"
                              onClick={() => {
                                setQuestion(messages[i - 1].text)
                                document.querySelector('[aria-label="Ask a question about your dataset"]')?.focus()
                              }}>
                              Edit question
                            </button>
                          )}
                        </div>
                      ) : message.error ? (
                      <div className="flex items-start gap-2
                        text-sm text-amber-300">
                        <CircleAlert size={18} className="shrink-0"/>
                        {message.error}
                      </div>
                    ) : (
                      <AnswerCard answer={message.answer}/>
                    )}
                  </div>
                </>
              )}
            </div>
          ))}

          {loading && (
            <div role="status" className="flex items-center gap-3
              rounded-xl bg-slate-900 p-4 text-sm text-violet-300">
              <Loader2 size={20} className="animate-spin"/>
              Analyzing your dataset...
            </div>
          )}

          <div ref={bottom}/>
        </div>

        {messages.length > 0 && suggestions.length > 0 && (
          <details className="border-t border-slate-800 px-5 py-3">
            <summary className="cursor-pointer text-sm font-medium
              text-violet-300">
              <Sparkles size={16} className="mr-2 inline"/>
              Suggested Questions ({suggestions.length})
            </summary>

            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {suggestions.map(text => (
                <button
                  key={text}
                  type="button"
                  disabled={loading || !!question.trim()}
                  onClick={() => ask(text)}
                  className="flex items-center gap-2 rounded-lg
                    border border-slate-700 bg-slate-900 p-3
                    text-left text-xs hover:border-violet-500
                    disabled:opacity-50">
                  <Calculator size={16}
                    className="shrink-0 text-violet-400"/>
                  <span className="min-w-0 break-words">
                    {text}
                  </span>
                </button>
              ))}
            </div>

            <p className="mt-3 text-xs text-slate-500">
              Suggestions are based on your active dataset.
            </p>
          </details>
        )}

        <ColumnMeanings
          key={`meanings-${activeDataset.dataset_id}`}
          datasetId={activeDataset.dataset_id}
          analysis={analysis}
          disabled={loading}
        />

        <QuestionBuilder
          key={`builder-${activeDataset.dataset_id}`}
          analysis={analysis}
          datasetId={activeDataset.dataset_id}
          onAsk={ask}
          disabled={loading || !!question.trim() || !activeDataset}
        />

        <form onSubmit={event => {
          event.preventDefault()
          ask(question)
        }} className="border-t border-slate-800 p-5">

          <div className="flex items-end gap-3">
            <textarea
              value={question}
              onKeyDown={event => {
                if (
                  event.key === 'Enter' &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault()

                  if (
                    !event.repeat &&
                    !loading &&
                    question.trim()
                  ) {
                    ask(question)
                  }
                }
              }}
              onChange={event => setQuestion(event.target.value)}
              aria-label="Ask a question about your dataset"
              placeholder="Ask a question about your dataset..."
              maxLength={2000}
              rows={2}
              className="min-w-0 flex-1 resize-none rounded-xl
              border border-slate-700 bg-[#080D19] p-4
              text-sm outline-none focus:border-violet-500"
            />

            <button type="submit"
              disabled={loading || !question.trim()}
              className="rounded-xl bg-violet-600 p-4
              hover:bg-violet-500 disabled:opacity-40">
              <Send size={22}/>
            </button>
          </div>

          <p className="mt-3 flex items-center justify-center gap-2
            text-center text-xs text-slate-500">
            <ShieldCheck size={14}/>
            Read-only analysis · Local hybrid AI engine
          </p>

          <p className="mt-2 text-center text-xs text-slate-500">
            Each question is analyzed independently.
          </p>
        </form>

      </section>
    </div>
  )
}
