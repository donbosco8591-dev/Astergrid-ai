
import {
  Activity, ShieldCheck, AlertTriangle, Lightbulb
} from 'lucide-react'

export default function ModelHealthDashboard({ report }) {

  const health = report?.model_health

  if (!health) {
    return (
      <div className="mt-6 rounded-xl border border-slate-700 p-4">
        <h3 className="font-semibold">Model Health Diagnostics</h3>
        <p className="mt-2 text-sm text-slate-400">
          Diagnostics are unavailable for this model.
          Train a new model to generate a health assessment.
        </p>
      </div>
    )
  }

  const regression = health.metric === 'MAE'

  const formatScore = value => {
    if (value == null || !Number.isFinite(Number(value))) {
      return 'Unavailable'
    }

    return regression
      ? Number(value).toLocaleString('en-IN', {
          maximumFractionDigits: 4
        })
      : (Number(value) * 100).toFixed(2) + '%'
  }

  const checks = [
    {
      title: 'Overfitting Risk',
      warning: health.overfitting_risk === 'elevated',
      good: 'No strong signal',
      bad: 'Elevated risk'
    },
    {
      title: 'Underfitting Risk',
      warning: health.underfitting_risk === 'possible',
      good: 'No strong signal',
      bad: 'Possible risk'
    },
    {
      title: 'Model Stability',
      warning: health.model_stability === 'variable',
      good: 'Relatively stable',
      bad: 'Variable performance'
    },
    {
      title: 'Generalization',
      warning: health.generalization === 'performance_drop',
      good: 'No large performance drop',
      bad: 'Performance drop detected'
    }
  ]

  const scores = [
    ['Training', health.training_score],
    ['Cross-validation', health.validation_score],
    ['Held-out test', health.test_score],
    ['CV baseline', health.baseline_score]
  ]

  const maximum = Math.max(
    ...scores.map(([, value]) => Number(value) || 0),
    0.000001
  )

  return (
    <section className="mt-6 rounded-2xl border border-slate-700 bg-slate-900/60 p-5">

      <div className="flex items-center gap-3">
        <Activity className="text-violet-400" size={22} />
        <div>
          <h3 className="text-lg font-semibold">
            Model Health Diagnostics
          </h3>
          <p className="text-xs text-slate-400">
            Evidence-based performance indicators
          </p>
        </div>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">

        {checks.map(item => {

          const Icon = item.warning
            ? AlertTriangle : ShieldCheck

          return (
            <div
              key={item.title}
              className="rounded-xl border border-slate-700 bg-slate-950/40 p-4"
            >
              <div className="flex items-center gap-2">
                <Icon
                  size={17}
                  className={item.warning
                    ? 'text-amber-400'
                    : 'text-emerald-400'}
                />
                <span className="text-sm text-slate-300">
                  {item.title}
                </span>
              </div>

              <p className={'mt-2 text-sm font-medium ' +
                (item.warning
                  ? 'text-amber-400'
                  : 'text-emerald-400')}>
                {item.warning ? item.bad : item.good}
              </p>
            </div>
          )
        })}

      </div>

      <div className="mt-6">
        <h4 className="font-semibold">
          Performance Comparison
        </h4>

        <p className="mt-1 text-xs text-slate-400">
          {regression
            ? 'MAE - Lower is better'
            : 'Macro F1 - Higher is better'}
        </p>

        <div className="mt-4 space-y-4">

          {scores.map(([label, value], index) => (
            <div key={label}>
              <div className="mb-2 flex justify-between text-sm">
                <span>{label}</span>
                <span className="font-medium">
                  {formatScore(value)}
                </span>
              </div>

              <div className="h-2.5 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={'h-full rounded-full ' +
                    (index === 3
                      ? 'bg-slate-500'
                      : 'bg-violet-500')}
                  style={{
                    width: Math.max(0, Math.min(
                      100,
                      Number(value) /
                      (regression ? maximum : 1) * 100
                    )) + '%'
                  }}
                />
              </div>
            </div>
          ))}

        </div>
      </div>

      {!regression &&
        Array.isArray(report?.class_reliability?.classes) &&
        report.class_reliability.classes.length > 0 && (

        <div className="mt-6 rounded-xl border border-slate-700
          bg-slate-950/30 p-4">

          <div className="flex flex-wrap items-center
            justify-between gap-3">

            <div>
              <h4 className="flex items-center gap-2 font-semibold">
                <Activity size={18} className="text-violet-400"/>
                Class Reliability Analysis
              </h4>

              <p className="mt-1 text-xs text-slate-400">
                Individual class performance on held-out test data
              </p>
            </div>

            <span className="rounded-full bg-violet-500/10
              px-3 py-1 text-xs text-violet-300">
              {report.class_reliability.class_count} classes
            </span>
          </div>

          {report.class_reliability.critical_warning && (
            <div role="alert"
              className="mt-4 rounded-xl border border-red-500/30
              bg-red-500/10 p-4">

              <div className="flex items-center gap-2
                font-semibold text-red-400">
                <AlertTriangle size={18}/>
                Critical classification warning
              </div>

              <p className="mt-2 text-sm text-red-300">
                The model failed to detect every test sample
                in one or more classes. Overall accuracy
                may be misleading.
              </p>

              <p className="mt-2 break-words text-xs text-red-300">
                Completely missed classes — {
                  report.class_reliability.missed_classes?.join(', ')
                }
              </p>
            </div>
          )}

          <div className="mt-4 overflow-x-auto rounded-xl
            border border-slate-700">

            <table className="w-full min-w-[850px]
              text-left text-sm">

              <caption className="sr-only">
                Performance metrics for each target class
              </caption>

              <thead className="bg-slate-800 text-xs
                text-slate-300">

                <tr>
                  {[
                    'Class', 'Actual', 'Correct', 'Missed',
                    'Precision', 'Recall', 'F1 Score', 'Status'
                  ].map(title => (
                    <th key={title} scope="col"
                      className="whitespace-nowrap px-3 py-3">
                      {title}
                    </th>
                  ))}
                </tr>

              </thead>

              <tbody>
                {report.class_reliability.classes.map((item, i) => {

                  const missed = item.status === 'missed_class'
                  const low = item.status === 'low_recall'

                  const limited =
                    item.status === 'insufficient_test_data' ||
                    item.actual_samples < 10

                  const normal =
                    item.status === 'no_threshold_warning'

                  const label = missed
                    ? 'Critical'
                    : low
                    ? 'Low recall'
                    : limited
                    ? 'Limited data'
                    : normal
                    ? 'No warning'
                    : 'Unavailable'

                  const color = missed
                    ? 'bg-red-500/10 text-red-400'
                    : low || limited
                    ? 'bg-amber-500/10 text-amber-400'
                    : normal
                    ? 'bg-emerald-500/10 text-emerald-400'
                    : 'bg-slate-500/10 text-slate-400'

                  const count = value =>
                    Number.isFinite(value)
                      ? value.toLocaleString('en-IN')
                      : '—'

                  const percent = value =>
                    Number.isFinite(value)
                      ? (value * 100).toFixed(2) + '%'
                      : '—'

                  return (
                    <tr key={i}
                      className="border-t border-slate-700
                        hover:bg-slate-800/40">

                      <th scope="row"
                        className="max-w-48 break-words px-3 py-3
                          font-medium text-slate-200">
                        {item.class}
                      </th>

                      <td className="px-3 py-3">
                        {count(item.actual_samples)}
                      </td>

                      <td className="px-3 py-3 text-emerald-400">
                        {count(item.correct_predictions)}
                      </td>

                      <td className={'px-3 py-3 ' +
                        (item.missed_predictions > 0
                          ? 'text-amber-400'
                          : 'text-slate-400')}>
                        {count(item.missed_predictions)}
                      </td>

                      <td className="px-3 py-3">
                        {percent(item.precision)}
                      </td>

                      <td className={'px-3 py-3 font-medium ' +
                        (missed || low
                          ? 'text-amber-400'
                          : 'text-slate-200')}>
                        {percent(item.recall)}
                      </td>

                      <td className="px-3 py-3">
                        {percent(item.f1_score)}
                      </td>

                      <td className="px-3 py-3">
                        <span className={
                          'whitespace-nowrap rounded-full px-3 ' +
                          'py-1 text-xs font-medium ' + color
                        }>
                          {label}
                        </span>
                      </td>

                    </tr>
                  )
                })}
              </tbody>

            </table>

          </div>

          <div className="mt-4 space-y-2 text-xs
            leading-relaxed text-slate-400">

            <p>
              Precision measures how often predictions
              for a class are correct.
            </p>

            <p>
              Recall measures how many actual members
              of a class the model successfully detects.
            </p>

            <p>
              F1 combines precision and recall.
              A dash indicates an unavailable metric.
            </p>

            <p>
              Results based on fewer than 10 actual test
              samples may be unstable. Review each class
              before relying on overall performance.
            </p>

          </div>

        </div>
      )}

      <div className="mt-6 rounded-xl border border-violet-500/20 bg-violet-500/5 p-4">

        <div className="flex items-center gap-2">
          <Lightbulb size={18} className="text-violet-400" />
          <h4 className="font-semibold">
            Improvement Recommendations
          </h4>
        </div>

        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-300">
          {(health.recommendations || []).map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>

      </div>

      <p className="mt-4 text-xs leading-relaxed text-slate-400">
        {health.note}
      </p>

    </section>
  )
}
