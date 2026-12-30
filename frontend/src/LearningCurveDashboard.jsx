
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts'

import {
  TrendingUp, ShieldCheck
} from 'lucide-react'

export default function LearningCurveDashboard({ report }) {

  const curve = report?.learning_curve

  if (!curve || curve.status === 'disabled') {
    return null
  }

  if (curve.status !== 'available') {
    return (
      <section className="mt-6 rounded-2xl border border-slate-700 p-5">
        <h3 className="font-semibold">
          Learning Curve Analysis
        </h3>
        <p className="mt-2 text-sm text-amber-400">
          {curve.note || 'Learning curve unavailable.'}
        </p>
      </section>
    )
  }

  const classification = curve.higher_is_better

  const format = value => {
    if (value == null || !Number.isFinite(Number(value))) {
      return 'Unavailable'
    }

    return classification
      ? (Number(value) * 100).toFixed(2) + '%'
      : Number(value).toLocaleString('en-IN', {
          maximumFractionDigits: 4
        })
  }

  const points = (curve.points || []).map(point => ({
    ...point,
    size: Math.round(point.training_fraction * 100) + '%',
    training: point.status === 'available'
      ? point.training_score : null,
    validation: point.status === 'available'
      ? point.validation_score : null
  }))

  const groupAware = curve.strategy === 'group_aware'
  const temporal = curve.strategy === 'temporal'

  return (
    <section className="mt-6 rounded-2xl border border-slate-700 bg-slate-900/60 p-5">

      <div className="flex items-center gap-3">
        <TrendingUp className="text-violet-400" size={22}/>

        <div>
          <h3 className="text-lg font-semibold">
            Learning Curve Analysis
          </h3>

          <p className="text-xs text-slate-400">
            {curve.metric} -
            {classification
              ? ' Higher is better'
              : ' Lower is better'}
          </p>
        </div>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">

        <div className="rounded-xl border border-slate-700 p-3">
          <p className="text-xs text-slate-400">
            Validation Strategy
          </p>
          <p className="mt-1 font-semibold">
            {temporal ? 'Time-Aware' : groupAware ? 'Group-Aware' : 'Random'}
          </p>
        </div>

        <div className="rounded-xl border border-slate-700 p-3">
          <p className="text-xs text-slate-400">
            Validation Folds
          </p>
          <p className="mt-1 font-semibold">
            {points[0]?.total_folds ?? 'Unavailable'}
          </p>
        </div>

      </div>

      <div className="mt-6 h-72 w-full">

        <ResponsiveContainer width="100%" height="100%">

          <LineChart data={points}>

            <CartesianGrid
              stroke="#334155"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="size"
              stroke="#94a3b8"
            />

            <YAxis
              stroke="#94a3b8"
              domain={classification ? [0, 1] : [0, 'auto']}
              tickFormatter={value =>
                classification
                  ? Math.round(value * 100) + '%'
                  : Number(value).toLocaleString('en-IN')
              }
            />

            <Tooltip
              formatter={value => format(value)}
              contentStyle={{
                backgroundColor: '#0f172a',
                borderColor: '#334155',
                borderRadius: 12,
                color: '#f8fafc'
              }}
            />

            <Legend/>

            <Line
              type="linear"
              dataKey="training"
              name="Training"
              stroke="#a78bfa"
              strokeWidth={3}
              dot={{ r: 4 }}
              connectNulls={false}
              isAnimationActive={false}
            />

            <Line
              type="linear"
              dataKey="validation"
              name="Validation"
              stroke="#34d399"
              strokeWidth={3}
              dot={{ r: 4 }}
              connectNulls={false}
              isAnimationActive={false}
            />

          </LineChart>

        </ResponsiveContainer>

      </div>

      <p className="mt-2 text-center text-xs text-slate-400">
        {temporal
          ? 'Requested training percentage using safe chronological prefixes'
          : 'Percentage of available fold training'}
        {!temporal && (groupAware ? ' groups' : ' records')}
      </p>

      <div className="mt-6 overflow-x-auto">

        <table className="w-full text-left text-sm">

          <thead className="text-xs text-slate-400">
            <tr>
              <th className="p-3">Subset</th>
              <th className="p-3">Avg. Records</th>
              <th className="p-3">Training</th>
              <th className="p-3">Validation</th>
              <th className="p-3">Folds</th>
            </tr>
          </thead>

          <tbody>
            {points.map(point => (
              <tr
                key={point.size}
                className="border-t border-slate-700"
              >
                <td className="p-3">{point.size}</td>

                <td className="p-3">
                  {point.average_training_records
                    ?.toLocaleString('en-IN') ?? '-'}
                </td>

                <td className="p-3 text-violet-400">
                  {format(point.training)}
                </td>

                <td className="p-3 text-emerald-400">
                  {format(point.validation)}
                </td>

                <td className="p-3">
                  {point.successful_folds}/
                  {point.total_folds}
                </td>
              </tr>
            ))}
          </tbody>

        </table>

      </div>

      {curve.held_out_test_used === false && (
        <div className="mt-5 flex items-center gap-2 text-sm text-emerald-400">
          <ShieldCheck size={18}/>
          Held-out test data excluded
        </div>
      )}

      <p className="mt-3 text-xs leading-relaxed text-slate-400">
        {curve.note}
      </p>

    </section>
  )
}
