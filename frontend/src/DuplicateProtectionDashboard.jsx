
import {
  ShieldCheck,
  ShieldAlert,
  CircleAlert
} from 'lucide-react'

export default function DuplicateProtectionDashboard({ report }) {

  const split = report?.split_info
  const protection = split?.duplicate_protection

  if (!protection) {
    return null
  }

  const verified =
    protection.protection_verified === true &&
    protection.holdout_protection_group_overlap === 0 &&
    protection.cv_protection_group_overlap === 0

  const strategy =
    split.split_strategy === 'temporal'
      ? 'Time-Aware + Duplicate Protection'
      : split.split_strategy === 'duplicate_aware'
      ? 'Automatic Duplicate-Aware'
      : split.split_strategy === 'group_aware'
        ? 'Group-Aware + Duplicate Protection'
        : 'Random - No Identical Inputs Detected'

  const metrics = [
    ['Identical Feature Rows',
      protection.duplicate_feature_rows],

    ['Exact Duplicate Rows',
      protection.exact_duplicate_rows],

    ['Conflicting Target Patterns',
      protection.conflicting_target_patterns],

    ['Protection Groups',
      protection.protection_groups],

    ['Holdout Overlap',
      protection.holdout_protection_group_overlap],

    ['Validation Overlap',
      protection.cv_protection_group_overlap]
  ]

  const format = value =>
    value == null
      ? 'Unavailable'
      : Number(value).toLocaleString('en-IN')

  return (
    <section className="rounded-2xl border border-slate-700 bg-slate-900/60 p-5">

      <div className="flex items-center gap-3">

        {verified
          ? <ShieldCheck
              className="text-emerald-400"
              size={26}
            />
          : <ShieldAlert
              className="text-amber-400"
              size={26}
            />
        }

        <div>
          <h3 className="text-lg font-semibold">
            Duplicate Leakage Protection
          </h3>

          <p className="text-xs text-slate-400">
            Intelligent validation safeguards
          </p>
        </div>

      </div>

      <div className="mt-4 rounded-xl border border-slate-700 p-4">

        <p className="text-xs text-slate-400">
          Effective Validation Strategy
        </p>

        <p className="mt-1 text-sm font-semibold text-violet-400">
          {strategy}
        </p>

      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-3">

        {metrics.map(([label, value]) => (

          <div
            key={label}
            className="rounded-xl border border-slate-700 p-4"
          >

            <p className="text-xs text-slate-400">
              {label}
            </p>

            <p className="mt-2 text-2xl font-semibold">
              {format(value)}
            </p>

          </div>

        ))}

      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">

        <div className="rounded-xl border border-slate-700 p-4">

          <p className="text-xs text-slate-400">
            Largest Protection Group
          </p>

          <p className="mt-1 font-semibold">
            {format(protection.largest_protection_group)}
            {' '}records
          </p>

          <p className="mt-1 text-xs text-slate-400">
            {format(protection.largest_group_percentage)}%
            {' '}of prepared records
          </p>

        </div>

        <div className="rounded-xl border border-slate-700 p-4">

          <p className="text-xs text-slate-400">
            Records Removed by Protection
          </p>

          <p className="mt-1 font-semibold">
            {format(protection.records_removed)}
          </p>

        </div>

      </div>

      {protection.conflicting_target_patterns > 0 && (

        <div className="mt-4 flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">

          <CircleAlert
            className="shrink-0 text-amber-400"
            size={20}
          />

          <div>

            <p className="text-sm font-semibold text-amber-400">
              Different Targets for Identical Inputs
            </p>

            <p className="mt-1 text-xs text-slate-300">
              {format(protection.conflicting_target_records)}
              {' '}records share identical input patterns
              with different target values.
              This may reflect legitimate variation,
              noise or missing explanatory features.
              No automatic deletion was performed.
            </p>

          </div>

        </div>

      )}

      <div className={
        'mt-4 rounded-xl border p-4 ' +
        (verified
          ? 'border-emerald-500/30 bg-emerald-500/10'
          : 'border-amber-500/30 bg-amber-500/10')
      }>

        <p className={
          'text-sm font-semibold ' +
          (verified
            ? 'text-emerald-400'
            : 'text-amber-400')
        }>
          {verified
            ? 'Protection Group Separation Verified'
            : 'Protection Verification Unavailable'}
        </p>

        <p className="mt-2 text-xs text-slate-300">
          {verified
            ? 'No protection groups overlap between development and held-out testing or across training and validation folds.'
            : 'Review the validation configuration before relying on model results.'}
        </p>

      </div>

      <p className="mt-4 text-xs leading-relaxed text-slate-400">
        Duplicate detection uses selected, prepared
        predictive features. Exact duplicate rows also
        include the target value. Counts represent
        additional occurrences beyond the first.
        This safeguard does not detect near-duplicates,
        future information or every form of data leakage.
      </p>

    </section>
  )
}
