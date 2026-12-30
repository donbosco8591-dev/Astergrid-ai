import {
  SlidersHorizontal,
  ShieldCheck,
  Info
} from 'lucide-react'

export default function HyperparameterDashboard({ report }) {

  const tuning = report?.hyperparameter_tuning

  if (!tuning?.enabled) return null

  const configurations =
    tuning.candidate_configurations ?? {}

  const results = Array.isArray(report.model_comparison)
    ? report.model_comparison
    : []

  const tunedNames = Object.keys(configurations)

  const classification =
    report.problem_type === 'classification'

  const metric = classification ? 'Macro F1' : 'MAE'

  const validResults = results.filter(
    item => Number.isFinite(item.cv_mean)
  )

  const standardResults = validResults
    .filter(item => !tunedNames.includes(item.model))
    .sort((a, b) => classification
      ? b.cv_mean - a.cv_mean
      : a.cv_mean - b.cv_mean
    )

  const standard = standardResults[0]

  const selected = validResults.find(
    item => item.model === tuning.selected_model
  )

  const improvement = standard && selected
    ? classification
      ? selected.cv_mean - standard.cv_mean
      : standard.cv_mean - selected.cv_mean
    : null

  const relativeImprovement =
    improvement !== null && standard.cv_mean > 0
      ? improvement / standard.cv_mean * 100
      : null

  const selectedParams =
    configurations[tuning.selected_model]

  const format = value =>
    Number.isFinite(value)
      ? value.toLocaleString('en-US', {
          maximumFractionDigits: 4
        })
      : 'Unavailable'

  const cards = [
    {
      label: 'Configurations evaluated',
      value: validResults.length
    },
    {
      label: 'Additional configurations',
      value: tuning.additional_candidates
    },
    {
      label: 'Best standard CV ' + metric,
      value: format(standard?.cv_mean)
    },
    {
      label: 'Selected CV ' + metric,
      value: format(selected?.cv_mean)
    }
  ]

  const parameterLabels = {
    max_depth: 'Maximum depth',
    min_samples_split: 'Minimum samples split',
    min_samples_leaf: 'Minimum samples leaf',
    max_features: 'Maximum features'
  }

  return (
    <section className="rounded-2xl border border-slate-700 bg-slate-900/60 p-6">

      <div className="flex items-start gap-3">
        <SlidersHorizontal
          size={24}
          className="mt-1 text-violet-400"
        />
        <div>
          <h3 className="text-lg font-semibold">
            Hyperparameter Optimization
          </h3>
          <p className="text-xs text-slate-400">
            Bounded model configuration search
          </p>
        </div>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(card => (
          <div
            key={card.label}
            className="rounded-xl border border-slate-700 bg-slate-950/40 p-4"
          >
            <p className="text-xs text-slate-400">
              {card.label}
            </p>
            <p className="mt-2 text-xl font-semibold">
              {card.value ?? 'Unavailable'}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-4 rounded-xl border border-violet-500/30 bg-violet-500/10 p-4">

        <p className="text-xs text-violet-300">
          Selected model
        </p>

        <p className="mt-1 font-semibold">
          {tuning.selected_model}
        </p>

        <p className="mt-2 text-sm text-slate-300">
          {tuning.tuned_candidate_selected
            ? 'A tuned configuration achieved the best validation ranking.'
            : 'The standard model was retained based on validation performance.'}
        </p>

        {improvement !== null && (
          <div className="mt-3">
            <p className="text-2xl font-semibold text-violet-300">
              {classification
                ? format(improvement * 100) + ' pp'
                : relativeImprovement !== null
                  ? format(relativeImprovement) + '%'
                  : format(improvement)}
            </p>
            <p className="text-xs text-slate-400">
              {classification
                ? 'Macro F1 change in percentage points'
                : relativeImprovement !== null
                  ? 'CV MAE reduction vs best standard model'
                  : 'Absolute CV MAE reduction'}
            </p>
          </div>
        )}

      </div>

      {selectedParams && (
        <div className="mt-5">
          <h4 className="font-medium">
            Selected Hyperparameters
          </h4>

          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {Object.entries(selectedParams).map(([key, value]) => (
              <div
                key={key}
                className="flex justify-between gap-3 rounded-lg border border-slate-700 p-3 text-sm"
              >
                <span className="text-slate-400">
                  {parameterLabels[key] ?? key}
                </span>
                <span className="font-medium">
                  {value === null
                    ? 'Unlimited'
                    : String(value)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {tuning.held_out_test_used_for_selection === false && (
        <div className="mt-5 flex items-center gap-2 text-sm text-emerald-400">
          <ShieldCheck size={18}/>
          Held-out test excluded from model selection.
        </div>
      )}

      <div className="mt-3 flex items-start gap-2 text-xs text-slate-400">
        <Info size={16} className="shrink-0"/>
        <p>
          This search compares predefined configurations
          using the same validation folds. Improvement is
          not guaranteed. Selected validation scores may
          be optimistic and do not establish independent
          generalization or eliminate overfitting.
        </p>
      </div>

    </section>
  )
}
