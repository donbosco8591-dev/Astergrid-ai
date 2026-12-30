import {
  BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Cell,
  ResponsiveContainer, ReferenceLine
} from 'recharts'

import { BrainCircuit, Info } from 'lucide-react'

export default function LocalExplanation({ prediction }) {

  const explanation = prediction?.explanation

  if (!explanation) return null

  if (explanation.status === 'unavailable') {
    return (
      <p className="mt-4 text-sm text-amber-300">
        {explanation.note}
      </p>
    )
  }

  const classification =
    prediction.problem_type === 'classification'

  const scale = classification ? 100 : 1

  const data = explanation.feature_effects.map(item => ({
    ...item,
    effect: item.effect * scale
  }))

  const unit = classification
    ? ' percentage points'
    : ' target units'

  const format = value =>
    Number(value).toLocaleString('en-IN', {
      maximumFractionDigits: 3
    })

  const strongest = data[0]

  return (
    <section className="mt-6 rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <h3 className="flex items-center gap-3 text-xl font-bold">
        <BrainCircuit className="text-violet-400"/>
        Individual Prediction Explanation
      </h3>

      <p className="mt-2 text-sm text-slate-400">
        {explanation.method}
      </p>

      <div className="mt-5 rounded-xl bg-violet-500/10 p-4">

        <p className="text-sm text-slate-400">
          Predicted {prediction.target}
        </p>

        <p className="mt-2 text-2xl font-bold text-violet-300">
          {classification
            ? prediction.prediction
            : format(prediction.prediction)}
        </p>

        {classification && (
          <p className="mt-2 text-sm text-slate-300">
            Model probability:
            {' '}{format(explanation.original_score * 100)}%
            {' (not calibrated confidence)'}
          </p>
        )}

      </div>

      <h4 className="mt-6 font-semibold">
        Feature Sensitivity
      </h4>

      <p className="mt-2 text-sm text-slate-400">
        {explanation.metric}
        {' relative to reference inputs.'}
      </p>

      <div
        className="mt-5 w-full"
        style={{height: Math.max(280, data.length * 48)}}
      >

        <ResponsiveContainer width="100%" height="100%">

          <BarChart data={data} layout="vertical">

            <CartesianGrid
              stroke="#253247"
              strokeDasharray="3 3"
            />

            <XAxis
              type="number"
              tick={{fill:'#94a3b8',fontSize:12}}
              tickFormatter={format}
            />

            <YAxis
              type="category"
              dataKey="feature"
              width={145}
              tick={{fill:'#cbd5e1',fontSize:12}}
            />

            <ReferenceLine x={0} stroke="#94a3b8"/>

            <Tooltip
              contentStyle={{
                backgroundColor:'#101827',
                border:'1px solid #334155',
                borderRadius:10
              }}
              itemStyle={{color:'#e2e8f0'}}
              formatter={value => format(value) + unit}
            />

            <Bar
              dataKey="effect"
              name="Feature Effect"
              barSize={28}
            >

              {data.map(item => (
                <Cell
                  key={item.feature}
                  fill={
                    item.effect > 0
                      ? '#8b5cf6'
                      : item.effect < 0
                      ? '#f59e0b'
                      : '#64748b'
                  }
                />
              ))}

            </Bar>

          </BarChart>

        </ResponsiveContainer>

      </div>

      <div className="mt-4 flex flex-wrap gap-5 text-xs">
        <span className="text-violet-400">
          ● Increases model score
        </span>
        <span className="text-amber-400">
          ● Decreases model score
        </span>
      </div>

      <div className="mt-6 overflow-x-auto">

        <table className="w-full text-left text-sm">

          <thead className="text-slate-400">
            <tr>
              <th className="p-3">Feature</th>
              <th>Your Input</th>
              <th>Reference</th>
              <th>Effect</th>
            </tr>
          </thead>

          <tbody>

            {data.map(item => (
              <tr
                key={item.feature}
                className="border-t border-slate-800"
              >

                <td className="p-3">{item.feature}</td>
                <td>{item.input_value}</td>
                <td>{item.reference_value}</td>

                <td className={
                  item.effect > 0
                    ? 'text-violet-400'
                    : item.effect < 0
                    ? 'text-amber-400'
                    : 'text-slate-400'
                }>
                  {item.effect > 0 ? '+' : ''}
                  {format(item.effect)}
                </td>

              </tr>
            ))}

          </tbody>

        </table>

      </div>

      {strongest && strongest.effect !== 0 && (
        <div className="mt-6 rounded-xl bg-slate-900 p-4">

          <h4 className="font-semibold">
            Key Prediction Insight
          </h4>

          <p className="mt-2 text-sm text-slate-300">
            {strongest.feature} produced the largest
            observed score change compared with its
            reference value: {format(strongest.effect)}
            {unit}.
          </p>

        </div>
      )}

      <div className="mt-5 flex gap-3 rounded-xl bg-violet-500/10 p-4">

        <Info
          size={20}
          className="shrink-0 text-violet-400"
        />

        <p className="text-xs text-slate-300">
          {explanation.note}
          {' Reference combinations may not represent real-world cases.'}
        </p>

      </div>

    </section>
  )
}
