
import { ShieldCheck, ShieldAlert, CalendarClock } from 'lucide-react'

export default function TemporalValidationDashboard({ report }) {

  const split = report?.split_info

  if (split?.split_strategy !== 'temporal') {
    return null
  }

  const folds = split.fold_details || []

  const verified =
    split.temporal_verified === true &&
    split.temporal_overlap === 0 &&
    split.cv_temporal_overlap === 0 &&
    folds.length === 5

  const format = value =>
    value == null
      ? 'Unavailable'
      : Number(value).toLocaleString('en-IN')

  const date = value =>
    value ? String(value).replace('T', ' ') : 'Unavailable'

  const metrics = [
    ['Time Column', split.time_column],
    ['Distinct Timestamps', format(split.distinct_timestamps)],
    ['Holdout Overlap', format(split.temporal_overlap)],
    ['CV Temporal Overlap', format(split.cv_temporal_overlap)]
  ]

  const development = Number(split.development_records) || 0
  const test = Number(split.test_records) || 0
  const total = development + test

  return (
    <section className="rounded-2xl border border-slate-700 bg-slate-900/60 p-5">

      <div className="flex items-center gap-3">
        <CalendarClock className="text-violet-400" size={26}/>
        <div>
          <h3 className="text-lg font-semibold">
            Temporal Leakage Protection
          </h3>
          <p className="text-xs text-slate-400">
            Chronological validation safeguards
          </p>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metrics.map(([label, value]) => (
          <div key={label}
            className="rounded-xl border border-slate-700 p-4">
            <p className="text-xs text-slate-400">{label}</p>
            <p className="mt-2 break-all text-xl font-semibold">
              {value ?? 'Unavailable'}
            </p>
          </div>
        ))}
      </div>

      <h4 className="mt-6 font-semibold">
        Chronological Holdout
      </h4>

      {total > 0 && (
        <div className="mt-3 flex h-10 overflow-hidden rounded-lg">
          <div
            className="flex items-center justify-center bg-blue-600 text-xs"
            style={{ width: development / total * 100 + '%' }}
          >
            {format(development)}
          </div>
          <div
            className="flex items-center justify-center bg-emerald-600 text-xs"
            style={{ width: test / total * 100 + '%' }}
          >
            {format(test)}
          </div>
        </div>
      )}

      <div className="mt-3 grid gap-3 md:grid-cols-2">

        <div className="rounded-xl border border-blue-500/30 p-4">
          <p className="font-semibold text-blue-400">
            Development ({format(split.development_percentage)}%)
          </p>
          <p className="mt-2 text-xs text-slate-300">
            From: {date(split.development_start)}
          </p>
          <p className="mt-1 text-xs text-slate-300">
            To: {date(split.development_end)}
          </p>
        </div>

        <div className="rounded-xl border border-emerald-500/30 p-4">
          <p className="font-semibold text-emerald-400">
            Held-out Test ({format(split.test_percentage)}%)
          </p>
          <p className="mt-2 text-xs text-slate-300">
            From: {date(split.test_start)}
          </p>
          <p className="mt-1 text-xs text-slate-300">
            To: {date(split.test_end)}
          </p>
        </div>

      </div>

      <h4 className="mt-6 font-semibold">
        Expanding-Window Cross-Validation
      </h4>

      <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-400">
        <span className="text-blue-400">Training records</span>
        <span className="text-amber-400">Validation records</span>
        <span>Remaining development records</span>
      </div>

      <div className="mt-4 space-y-4">
        {folds.map(fold => (
          <div key={fold.fold}>
            <div className="mb-2 flex flex-wrap justify-between gap-2 text-xs">
              <span>Fold {fold.fold}</span>
              <span className="text-slate-400">
                {format(fold.training_records)} train /
                {' '}{format(fold.validation_records)} validation
              </span>
            </div>

            <div className="flex h-5 overflow-hidden rounded bg-slate-800">
              <div
                className="bg-blue-600"
                style={{
                  width: fold.training_records /
                    Math.max(development, 1) * 100 + '%'
                }}
              />
              <div
                className="bg-amber-500"
                style={{
                  width: fold.validation_records /
                    Math.max(development, 1) * 100 + '%'
                }}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="mt-6 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-slate-400">
            <tr>
              <th className="p-3">Fold</th>
              <th className="p-3">Training End</th>
              <th className="p-3">Validation Start</th>
              <th className="p-3">Validation End</th>
            </tr>
          </thead>
          <tbody>
            {folds.map(fold => (
              <tr key={fold.fold}
                className="border-t border-slate-700">
                <td className="p-3">{fold.fold}</td>
                <td className="p-3">{date(fold.training_end)}</td>
                <td className="p-3">{date(fold.validation_start)}</td>
                <td className="p-3">{date(fold.validation_end)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className={
        'mt-5 rounded-xl border p-4 ' +
        (verified
          ? 'border-emerald-500/30 bg-emerald-500/10'
          : 'border-amber-500/30 bg-amber-500/10')
      }>
        <div className="flex items-center gap-2">
          {verified
            ? <ShieldCheck className="text-emerald-400" size={20}/>
            : <ShieldAlert className="text-amber-400" size={20}/>}
          <p className="text-sm font-semibold">
            {verified
              ? 'Chronological Separation Verified'
              : 'Temporal Verification Unavailable'}
          </p>
        </div>

        <p className="mt-2 text-xs text-slate-300">
          {verified
            ? 'The backend verified that training periods precede validation and held-out testing periods.'
            : 'Review the validation configuration before relying on these results.'}
        </p>
      </div>

      <p className="mt-4 text-xs leading-relaxed text-slate-400">
        Timelines use parsed timestamps normalized to UTC.
        Naive timestamps are treated as UTC.
        Fold bars represent record counts, not elapsed time.
        This validation does not detect future-derived features,
        delayed target availability or every form of leakage.
        It is not a dedicated time-series forecasting engine.
      </p>

    </section>
  )
}
