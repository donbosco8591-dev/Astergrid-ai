import TrainingProgressDashboard from './TrainingProgressDashboard.jsx'
import TemporalValidationDashboard from './TemporalValidationDashboard.jsx'
import LearningCurveDashboard from './LearningCurveDashboard.jsx'
import DuplicateProtectionDashboard from './DuplicateProtectionDashboard.jsx'
import ModelHealthDashboard from './ModelHealthDashboard.jsx'
import HyperparameterDashboard from './HyperparameterDashboard.jsx'
import SavedModels from './SavedModels.jsx'
import LocalExplanation from './LocalExplanation.jsx'
import XAIExplanation from './XAIExplanation.jsx'
import MLPerformanceCharts from './MLPerformanceCharts.jsx'
import { useState } from 'react'
import {
  BrainCircuit, TrendingUp, Database,
  Play, Loader2, CircleAlert,
  Calculator, Trophy
} from 'lucide-react'

const panel = 'rounded-2xl border border-slate-800 bg-[#101827] p-6'
const field = 'w-full rounded-xl border border-slate-700 bg-slate-900 p-3 text-sm'
const button = 'rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold hover:bg-violet-500 disabled:opacity-50'

function format(value) {
  if (value == null) return 'Unavailable'
  return typeof value === 'number'
    ? value.toLocaleString('en-IN', {
        maximumFractionDigits: 4
      })
    : String(value)
}

export default function PredictiveAnalytics({
  activeDataset, analysis, onNavigate, session, setSession
}) {
  const target = session.target ?? ''
  const setTarget = value => setSession(old => ({
    ...old,
    target: typeof value === 'function'
      ? value(old.target ?? '')
      : value
  }))
  const features = session.features ?? []
  const setFeatures = value => setSession(old => ({
    ...old,
    features: typeof value === 'function'
      ? value(old.features ?? [])
      : value
  }))
  const problemType = session.problemType ?? ''
  const setProblemType = value => setSession(old => ({
    ...old,
    problemType: typeof value === 'function'
      ? value(old.problemType ?? '')
      : value
  }))
  const splitStrategy = session.splitStrategy ?? 'random'
  const groupColumn = session.groupColumn ?? ''
  const timeColumn = session.timeColumn ?? ''

  const setTimeColumn = value => setSession(old => ({
    ...old, timeColumn: value
  }))

  const enableTuning = session.enableTuning ?? false

  const setEnableTuning = value =>
    setSession(old => ({
      ...old,
      enableTuning: value
    }))

  const includeLearningCurve =
    session.includeLearningCurve ?? false

  const setIncludeLearningCurve = value =>
    setSession(old => ({
      ...old,
      includeLearningCurve: value
    }))

  const setSplitStrategy = value => setSession(old => ({
    ...old, splitStrategy: value
  }))

  const setGroupColumn = value => setSession(old => ({
    ...old, groupColumn: value
  }))

  const inspection = session.inspection ?? null
  const setInspection = value => setSession(old => ({
    ...old,
    inspection: typeof value === 'function'
      ? value(old.inspection ?? null)
      : value
  }))
  const trained = session.trained ?? null
  const setTrained = value => setSession(old => ({
    ...old,
    trained: typeof value === 'function'
      ? value(old.trained ?? null)
      : value
  }))
  const values = session.values ?? {}
  const setValues = value => setSession(old => ({
    ...old,
    values: typeof value === 'function'
      ? value(old.values ?? {})
      : value
  }))
  const prediction = session.prediction ?? null
  const setPrediction = value => setSession(old => ({
    ...old,
    prediction: typeof value === 'function'
      ? value(old.prediction ?? null)
      : value
  }))
  const [busy, setBusy] = useState('')
  const [trainingJob, setTrainingJob] = useState(null)
  const [cancelledDataset, setCancelledDataset] = useState(null)
  const [error, setError] = useState('')

  const id = activeDataset?.dataset_id
  const numeric = analysis?.numeric_columns || []
  const columns = [...new Set([
    ...numeric,
    ...(analysis?.categorical_columns || []),
    ...Object.keys(analysis?.preview?.[0] || {})
  ])]

  async function request(action, body) {
    const response = await fetch(
      `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(id)}/ml/${action}`,
      {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(body)
      }
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail : 'Request failed.'
      )
    }

    return data
  }

  function resetResults() {
    setTrained(null)
    setPrediction(null)
    setValues({})
    setError('')
  }

  async function inspectTarget(column) {
    setTarget(column)
    setGroupColumn('')
    setTimeColumn('')
    setInspection(null)
    setProblemType('')
    resetResults()
    setFeatures([])

    if (!column) return

    setBusy('inspect')

    try {
      const data = await request('inspect', {
        target: column
      })

      setInspection(data.inspection)
      setProblemType(
        data.inspection.recommended_problem_type
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  async function train() {
    resetResults()
    setCancelledDataset(null)
    setBusy('train')

    try {
      const jobId = crypto.randomUUID()
      setTrainingJob({ datasetId: id, jobId })
      const data = await request('train', {
        job_id: jobId,
        target,
        features,
        problem_type: problemType,
        group_column: splitStrategy === 'group_aware'
          ? groupColumn : null,
        time_column: splitStrategy === 'temporal'
          ? timeColumn : null,
        enable_tuning: enableTuning,
        include_learning_curve: includeLearningCurve
      })

      setTrained(data)
    } catch (err) {
      if (err.message === 'Training cancelled.') {
        setCancelledDataset(id)
      } else {
        setError(err.message)
      }
    } finally {
      setBusy('')
    }
  }

  async function predict() {
    setPrediction(null)
    setError('')
    setBusy('predict')

    try {
      const data = await request('predict', {
        model_id: trained.model_id,
        values: Object.fromEntries(
          trained.report.features.map(
            col => [col, values[col]]
          )
        )
      })

      setPrediction(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  if (!id) return (
    <section className={panel}>
      <Database className="mb-4 text-violet-400" size={36}/>
      <h2 className="text-2xl font-bold">
        Predictive Analytics
      </h2>
      <p className="my-4 text-slate-400">
        Upload or load a dataset to begin.
      </p>
      <button className={button} onClick={onNavigate}>
        Dataset Management
      </button>
    </section>
  )

  const report = trained?.report

  return (
    <div className="space-y-6">

      <section className={panel}>
        <h2 className="flex items-center gap-3 text-2xl font-bold">
          <BrainCircuit className="text-violet-400"/>
          Predictive Analytics
        </h2>

        <p className="mt-2 text-slate-400">
          Train, compare and evaluate machine learning models.
        </p>

        <p className="mt-4 break-all text-sm text-violet-300">
          Active dataset: {activeDataset.filename}
        </p>
      </section>

      <SavedModels
        key={id}
        datasetId={id}
        currentId={trained?.model_id}
        busy={busy}
        setBusy={setBusy}
        onRestore={saved => {
          setError('')
          setInspection(null)
          setTarget(saved.report.target)
          setFeatures([...saved.report.features])
          setProblemType(saved.report.problem_type)
          setSplitStrategy(
            saved.report.split_info?.split_strategy === 'temporal'
              ? 'temporal'
              : saved.report.split_info?.split_strategy === 'group_aware'
                ? 'group_aware'
                : 'random'
          )
          setGroupColumn(
            saved.report.split_info?.group_column || ''
          )
          setTimeColumn(
            saved.report.split_info?.time_column || ''
          )
          setEnableTuning(
            saved.report.hyperparameter_tuning?.enabled === true
          )
          setValues({})
          setPrediction(null)
          setTrained(saved)
        }}
      />

      <section className={panel}>
        <h3 className="text-lg font-semibold">
          Model Configuration
        </h3>

        <div className="mt-5 grid gap-4 md:grid-cols-2">

          <label className="space-y-2 text-sm">
            <span>Target column</span>
            <select
              className={field}
              disabled={!!busy}
              value={target}
              onChange={e => inspectTarget(e.target.value)}
            >
              <option value="">Select target</option>
              {columns.map(col =>
                <option key={col}>{col}</option>
              )}
            </select>
          </label>

          <label className="space-y-2 text-sm">
            <span>Problem type</span>
            <select
              className={field}
              disabled={!!busy || !target}
              value={problemType}
              onChange={e => {
                setProblemType(e.target.value)
                resetResults()
              }}
            >
              <option value="">Select problem type</option>
              <option value="regression">Regression</option>
              <option value="classification">Classification</option>
            </select>
          </label>
        </div>

        {inspection && (
          <p className="mt-4 rounded-xl bg-violet-500/10 p-4 text-sm text-violet-300">
            Recommended: {inspection.recommended_problem_type}
            {' · '}{inspection.reason}
            {' · '}{inspection.valid_rows} valid records
          </p>
        )}

        <h4 className="mt-6 font-semibold">
          Input Features
        </h4>

        <p className="mt-2 text-xs text-slate-400">
          Avoid identifiers and columns containing future
          information or direct copies of the target.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {columns.filter(col =>
            col !== target &&
            !(splitStrategy === 'group_aware' && col === groupColumn) &&
            !(splitStrategy === 'temporal' && col === timeColumn)
          ).map(col => (
            <label key={col}
              className="flex items-center gap-3 rounded-xl border border-slate-700 p-3 text-sm">
              <input
                type="checkbox"
                className="accent-violet-500"
                disabled={!!busy || !target}
                checked={features.includes(col)}
                onChange={e => {
                  setFeatures(old => e.target.checked
                    ? [...old, col]
                    : old.filter(c => c !== col))
                  resetResults()
                }}
              />
              <span className="break-all">{col}</span>
            </label>
          ))}
        </div>

        <h4 className="mt-6 font-semibold">
          Training Strategy
        </h4>

        <div className="mt-4 grid gap-4 md:grid-cols-2">

          <label className="space-y-2 text-sm">
            <span>Validation strategy</span>
            <select
              className={field}
              disabled={!!busy}
              value={splitStrategy}
              onChange={e => {
                setSplitStrategy(e.target.value)
                setGroupColumn('')
                setTimeColumn('')
                resetResults()
              }}
            >
              <option value="random">
                Random Split (Automatic Duplicate Protection)
              </option>
              <option value="group_aware">
                Group-Aware Split
              </option>
              <option value="temporal">
                Time-Aware Validation
              </option>
            </select>
          </label>

          {splitStrategy === 'group_aware' && (
            <label className="space-y-2 text-sm">
              <span>Group column</span>
              <select
                className={field}
                disabled={!!busy || !target}
                value={groupColumn}
                onChange={e => {
                  const col = e.target.value
                  setGroupColumn(col)
                  setFeatures(old => old.filter(c => c !== col))
                  resetResults()
                }}
              >
                <option value="">Select group column</option>
                {columns.filter(col => col !== target).map(col => (
                  <option key={col} value={col}>{col}</option>
                ))}
              </select>
            </label>
          )}

        </div>

        {splitStrategy === 'temporal' && (
          <div className="mt-4 space-y-3">
            <label className="block space-y-2 text-sm">
              <span>Time column</span>
              <select
                className={field}
                disabled={!!busy || !target}
                value={timeColumn}
                onChange={e => {
                  const col = e.target.value
                  setTimeColumn(col)
                  setFeatures(old => old.filter(c => c !== col))
                  resetResults()
                }}
              >
                <option value="">Select date or timestamp column</option>
                {columns.filter(col => col !== target).map(col => (
                  <option key={col} value={col}>{col}</option>
                ))}
              </select>
            </label>
            <div className="rounded-xl border border-violet-500/30 bg-violet-500/10 p-4 text-sm text-violet-300">
              Earlier records are used for training and later
              records for validation and testing.
              Select an unambiguous date column.
              Combined entity-group validation is not supported.
            </div>
          </div>
        )}

        <div className="mt-4 flex h-9 overflow-hidden rounded-lg text-xs font-medium">
          <div className="flex w-[80%] items-center justify-center bg-blue-600">
            ~80% Development
          </div>
          <div className="flex w-[20%] items-center justify-center bg-emerald-600">
            ~20% Test
          </div>
        </div>

        <p className="mt-3 text-xs text-slate-400">
          {splitStrategy === 'temporal'
            ? 'Chronological holdout with expanding-window validation. Actual percentages depend on safe timestamp boundaries.'
            : splitStrategy === 'group_aware'
            ? 'Keeps selected entity groups separate across training, validation and testing. Actual percentages may vary with group sizes.'
            : 'Suitable for independent records. Identical inputs automatically trigger duplicate-aware splitting. Repeated entities may require group-aware splitting.'}
          {' '}Uses 5-fold cross-validation.
          Not intended for time-series forecasting.
        </p>

        {splitStrategy === 'group_aware' && (
          <div className="mt-3 rounded-xl border border-violet-500/30 bg-violet-500/10 p-4 text-sm text-violet-300">
            Choose a column representing repeated entities,
            such as customer, employee, patient or device IDs.
            The selected group column is excluded from
            predictive features.
          </div>
        )}

        <label className="mt-5 flex cursor-pointer items-start gap-3 rounded-xl border border-violet-500/30 bg-violet-500/5 p-4">
          <input
            type="checkbox"
            checked={enableTuning}
            disabled={!!busy}
            onChange={event =>
              setEnableTuning(event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-violet-500"
          />

          <div className="flex-1">
            <p className="font-medium text-violet-300">
              Advanced Model Tuning
            </p>

            <p className="mt-1 text-xs text-slate-400">
              Compare additional Random Forest configurations
              using cross-validation to identify better
              predictive performance.
            </p>

            {enableTuning && (
              <div className="mt-3 space-y-2 rounded-lg border border-violet-500/20 bg-slate-900/50 p-3 text-xs text-slate-300">
                <p>Additional configurations: 3</p>
                <p>Additional cross-validation fits: 15</p>
                <p>Existing validation protections retained.</p>
                <p>Held-out test data excluded from selection.</p>
                <p className="text-amber-300">
                  Training may take longer.
                  Performance improvement is not guaranteed.
                </p>
              </div>
            )}
          </div>
        </label>

        <label className="mt-5 flex cursor-pointer items-start gap-3 rounded-xl border border-slate-700 bg-slate-900/60 p-4">

          <input
            type="checkbox"
            checked={includeLearningCurve}
            disabled={!!busy}
            onChange={event =>
              setIncludeLearningCurve(event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-violet-500"
          />

          <div>
            <p className="text-sm font-semibold">
              Generate Learning Curve
            </p>

            <p className="mt-1 text-xs text-slate-400">
              Analyse how training data size affects
              model performance and generalization.
            </p>

            <p className="mt-2 text-xs text-amber-400">
              Optional: adds up to 20 model fittings.
              Supports up to 10,000 development records.
            </p>
          </div>

        </label>

        <button
          className={'mt-6 flex items-center gap-2 '+button}
          disabled={
            !!busy || !target || !problemType || !features.length ||
            (splitStrategy === 'group_aware' && !groupColumn) ||
            (splitStrategy === 'temporal' && !timeColumn)
          }
          onClick={train}
        >
          {busy === 'train'
            ? <Loader2 className="animate-spin" size={18}/>
            : <Play size={18}/>}
          {busy === 'train'
            ? 'Training and comparing models...'
            : 'Train & Compare Models'}
        </button>

        {busy === 'train' && (
          <p className="mt-3 text-sm text-slate-400">
            Training {
              (problemType === 'regression' ? 5 : 4)
              + (enableTuning ? 3 : 0)
            } model configurations with cross-validation.
            {enableTuning &&
              ' Advanced model tuning is enabled.'}
            {includeLearningCurve &&
              ' Learning curve analysis is also enabled.'}
            {' '}Please keep this page open.
          </p>
        )}
      </section>

      {cancelledDataset === id && id && (
        <div
          role="status"
          className="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4"
        >
          <h3 className="font-semibold text-amber-400">
            Training Cancelled
          </h3>
          <p className="mt-1 text-sm text-slate-400">
            Training stopped safely. No new model was saved.
            You can adjust your settings and train again.
          </p>
          <button
            type="button"
            onClick={() => setCancelledDataset(null)}
            className="mt-3 text-sm font-medium text-amber-400"
          >
            Dismiss
          </button>
        </div>
      )}

      {trainingJob?.datasetId === id &&
        (busy === 'train' ||
          trained?.training_summary?.job_id === trainingJob.jobId) && (
        <TrainingProgressDashboard
          key={trainingJob.jobId}
          datasetId={id}
          jobId={trainingJob.jobId}
          summary={trained?.training_summary}
        />
      )}

      {error && (
        <div role="alert"
          className="flex gap-3 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          <CircleAlert size={20}/>
          {error}
        </div>
      )}

      {report && (
        <>
          <section className={panel}>
            <div className="flex items-center gap-3">
              <Trophy className="text-amber-400"/>
              <div>
                <p className="text-xs text-slate-400">
                  Best cross-validation model
                </p>
                <h3 className="text-xl font-bold">
                  {report.best_model}
                </h3>
              </div>
            </div>

            <div className="mt-5 rounded-xl border border-slate-700 bg-slate-900 p-4">
              <h4 className="font-semibold">
                Validation Summary
              </h4>

              <p className="mt-2 text-sm text-violet-300">
                {report.split_info?.split_strategy === 'temporal'
                  ? 'Time-Aware Validation'
                  : report.split_info?.split_strategy === 'group_aware'
                  ? 'Group-Aware Validation'
                  : report.split_info?.split_strategy === 'duplicate_aware'
                    ? 'Automatic Duplicate-Aware Validation'
                    : 'Standard Random Validation'}
              </p>

              <div className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
                <p>Development records: {format(report.split_info?.development_records)}</p>
                <p>Test records: {format(report.split_info?.test_records)}</p>
                <p>Validation folds: {format(report.split_info?.cross_validation_folds)}</p>
              </div>

              {['group_aware', 'duplicate_aware'].includes(
                report.split_info?.split_strategy
              ) && (
                <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2">

                  {report.split_info.group_column && (
                    <p>Entity column: {report.split_info.group_column}</p>
                  )}

                  {report.split_info.duplicate_protection
                    ?.original_entity_groups != null && (
                    <p>
                      Original entity groups: {format(
                        report.split_info.duplicate_protection
                          .original_entity_groups
                      )}
                    </p>
                  )}

                  <p>
                    {report.split_info.duplicate_protection
                      ? 'Total protection groups'
                      : 'Total groups'}:
                    {' '}{format(report.split_info.total_groups)}
                  </p>

                  <p>Development groups: {format(report.split_info.development_groups)}</p>
                  <p>Test groups: {format(report.split_info.test_groups)}</p>
                  <p>Test percentage: {format(report.split_info.test_percentage)}%</p>
                  <p>Group overlap: {format(report.split_info.group_overlap)}</p>
                  <p>CV group overlap: {format(report.split_info.cv_group_overlap)}</p>

                </div>
              )}
            </div>

            <h4 className="mt-6 font-semibold">
              Model Comparison
            </h4>

            <p className="mt-2 text-xs text-slate-400">
              {report.selection_metric}
              {' · '}
              {report.problem_type === 'regression'
                ? 'Lower is better'
                : 'Higher is better'}
            </p>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-slate-400">
                  <tr>
                    <th className="p-3">Model</th>
                    <th>CV Mean</th>
                    <th>CV Std</th>
                  </tr>
                </thead>
                <tbody>
                  {report.model_comparison.map(m => (
                    <tr key={m.model}
                      className="border-t border-slate-800">
                      <td className="p-3">{m.model}</td>
                      <td>{format(m.cv_mean)}</td>
                      <td>{format(m.cv_std)}</td>
                    </tr>
                  ))}
                  <tr className="border-t border-slate-800 text-slate-400">
                    <td className="p-3">Baseline</td>
                    <td>{format(report.baseline_cv_score)}</td>
                    <td>—</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <p className={'mt-4 text-sm '+(
              report.beats_baseline
                ? 'text-emerald-400'
                : 'text-amber-300'
            )}>
              {report.beats_baseline
                ? 'Model outperformed the validation baseline.'
                : 'Model did not outperform the validation baseline.'}
            </p>

            {report.data_info.warnings.map((w,i) => (
              <p key={i} className="mt-2 text-sm text-amber-300">
                {w}
              </p>
            ))}
          </section>

          <section className={panel}>
            <h3 className="flex items-center gap-2 text-lg font-semibold">
              <TrendingUp className="text-violet-400"/>
              Final Test Performance
            </h3>

            <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {Object.entries(report.test_metrics)
                .filter(([k]) =>
                  !['confusion_matrix','class_labels'].includes(k))
                .map(([k,v]) => (
                  <div key={k}
                    className="rounded-xl bg-slate-900 p-4">
                    <p className="text-xs uppercase text-slate-400">
                      {k.replaceAll('_',' ')}
                    </p>
                    <p className="mt-2 text-2xl font-bold text-violet-300">
                      {format(v)}
                    </p>
                    <p className="mt-2 text-xs text-slate-500">
                      Baseline: {format(report.baseline_test_metrics[k])}
                    </p>
                  </div>
                ))}
            </div>

            <p className="mt-4 text-xs text-slate-400">
              Evaluated on {report.split_info.test_records}
              {' '}held-out records. Performance is not a
              guarantee of future prediction accuracy.
            </p>
          </section>

          <MLPerformanceCharts report={report} />

          <TemporalValidationDashboard report={report} />

          <DuplicateProtectionDashboard report={report} />

          <ModelHealthDashboard report={report} />
          <HyperparameterDashboard report={report} />

          <LearningCurveDashboard report={report} />

          <XAIExplanation report={report} />

          <section className={panel}>
            <h3 className="flex items-center gap-2 text-lg font-semibold">
              <Calculator className="text-violet-400"/>
              Interactive Prediction
            </h3>

            <div className="mt-5 grid gap-4 md:grid-cols-2">
              {report.features.map(col => {
                const schema = report.input_schema?.[col]

                const updateValue = value => {
                  setValues(old => ({
                    ...old, [col]: value
                  }))
                  setPrediction(null)
                }

                return (
                  <label key={col} className="space-y-2 text-sm">

                    <span>{col}</span>

                    {schema?.type === 'category' ? (

                      <select
                        className={field}
                        disabled={!!busy}
                        value={values[col] ?? ''}
                        onChange={e => updateValue(e.target.value)}
                      >
                        <option value="">Select {col}</option>

                        {schema.options.map(option => (
                          <option key={option} value={option}>
                            {option}
                          </option>
                        ))}

                      </select>

                    ) : (

                      <input
                        className={field}
                        type={report.feature_info.numeric_features.includes(col)
                          ? 'number' : 'text'}
                        step="any"
                        disabled={!!busy}
                        value={values[col] ?? ''}
                        placeholder={'Enter '+col}
                        onChange={e => updateValue(e.target.value)}
                      />

                    )}

                    {schema?.type === 'number' && (

                      <div className="space-y-1">

                        <p className="text-xs text-slate-400">
                          Training range: {format(schema.minimum)}
                          {' - '}{format(schema.maximum)}
                        </p>

                        <p className="text-xs text-violet-300">
                          Median: {format(schema.median)}
                        </p>

                        {String(values[col] ?? '').trim() !== '' &&
                          schema.minimum != null &&
                          schema.maximum != null &&
                          (
                            Number(values[col]) < schema.minimum ||
                            Number(values[col]) > schema.maximum
                          ) && (

                          <p className="text-xs text-amber-300">
                            Outside training range. Prediction may be unreliable.
                          </p>

                        )}

                      </div>

                    )}

                  </label>
                )
              })}
            </div>

            <button
              className={'mt-5 '+button}
              disabled={!!busy || report.features.some(
                col => !String(values[col] ?? '').trim()
              )}
              onClick={predict}
            >
              {busy === 'predict'
                ? 'Predicting...'
                : 'Generate Prediction'}
            </button>

            {prediction && (
              <div className="mt-5 rounded-xl border border-violet-500/30 bg-violet-500/10 p-5">
                <p className="text-sm text-slate-400">
                  Predicted {prediction.target}
                </p>
                <p className="mt-2 text-3xl font-bold text-violet-300">
                  {format(prediction.prediction)}
                </p>
                {prediction.warnings.map((w,i) => (
                  <p key={i} className="mt-3 text-sm text-amber-300">
                    {w}
                  </p>
                ))}
              </div>
            )}

            {prediction && (
              <LocalExplanation prediction={prediction} />
            )}

          </section>
        </>
      )}
    </div>
  )
}
