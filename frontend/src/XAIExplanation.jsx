import {
  BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Cell,
  ResponsiveContainer, ReferenceLine
} from 'recharts'

import {
  BrainCircuit, Lightbulb, ShieldCheck
} from 'lucide-react'

const panel = 'rounded-2xl border border-slate-800 bg-[#101827] p-6'

export default function XAIExplanation({ report }) {

  const xai = report?.explainability

  if (!xai || xai.status === 'unavailable') {
    return (
      <section className={panel}>
        <h3 className="text-lg font-semibold">
          Explainable AI
        </h3>
        <p className="mt-3 text-slate-400">
          Feature importance is unavailable.
          Train a new model to generate explanations.
        </p>
      </section>
    )
  }

  const classification =
    report.problem_type === 'classification'

  const scale = classification ? 100 : 1

  const data = xai.feature_importance.map(item => ({
    feature: item.feature,
    importance: item.importance * scale,
    std: item.std * scale
  }))

  const top = xai.most_important_feature

  function format(value) {
    return Number(value).toLocaleString('en-IN', {
      maximumFractionDigits: 3
    })
  }

  return (
    <div className="space-y-6">

      <section className={panel}>

        <h2 className="flex items-center gap-3 text-xl font-bold">
          <BrainCircuit className="text-violet-400"/>
          Explainable AI
        </h2>

        <p className="mt-2 text-sm text-slate-400">
          Understand which features influence model performance.
        </p>

        <div className="mt-5 grid gap-4 md:grid-cols-3">

          <div className="rounded-xl bg-slate-900 p-4">
            <p className="text-xs text-slate-400">
              Most Important Feature
            </p>
            <p className="mt-2 break-all text-xl font-bold text-violet-300">
              {top || 'No positive importance'}
            </p>
          </div>

          <div className="rounded-xl bg-slate-900 p-4">
            <p className="text-xs text-slate-400">
              Explanation Method
            </p>
            <p className="mt-2 font-semibold">
              {xai.method}
            </p>
          </div>

          <div className="rounded-xl bg-slate-900 p-4">
            <p className="text-xs text-slate-400">
              Evaluated Test Records
            </p>
            <p className="mt-2 text-xl font-bold">
              {xai.evaluated_records}
            </p>
          </div>

        </div>

      </section>

      <section className={panel}>

        <h3 className="text-lg font-semibold">
          Global Feature Importance
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          {classification
            ? 'Macro F1 decrease in percentage points'
            : 'Increase in mean absolute error'}
          {' · Higher positive values indicate greater model dependence.'}
        </p>

        <div
          className="mt-6 w-full"
          style={{height: Math.max(300, data.length * 48)}}
        >

          <ResponsiveContainer width="100%" height="100%">

            <BarChart
              data={data}
              layout="vertical"
              margin={{left:20,right:30}}
            >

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
                formatter={format}
                cursor={{fill:'#1e293b'}}
              />

              <Bar
                dataKey="importance"
                name="Feature Importance"
                barSize={28}
              >

                {data.map(item => (
                  <Cell
                    key={item.feature}
                    fill={
                      item.importance < 0
                        ? '#f59e0b'
                        : item.feature === top
                        ? '#10b981'
                        : '#8b5cf6'
                    }
                  />
                ))}

              </Bar>

            </BarChart>

          </ResponsiveContainer>

        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">

            <thead className="text-slate-400">
              <tr>
                <th className="p-3">Feature</th>
                <th>Importance</th>
                <th>Std Deviation</th>
              </tr>
            </thead>

            <tbody>
              {data.map(item => (
                <tr
                  key={item.feature}
                  className="border-t border-slate-800"
                >
                  <td className="p-3">{item.feature}</td>
                  <td>{format(item.importance)}</td>
                  <td>{format(item.std)}</td>
                </tr>
              ))}
            </tbody>

          </table>
        </div>

      </section>

      <section className={panel}>

        <h3 className="flex items-center gap-2 font-semibold">
          <Lightbulb className="text-amber-400"/>
          Model Insights
        </h3>

        <p className="mt-4 text-sm text-slate-300">

          {top
            ? `The model relies most strongly on ${top}
               among the evaluated features. Review the
               quality and relevance of this feature
               before making business decisions.`
            : 'No feature showed positive average importance.'}

        </p>

        <p className="mt-3 text-sm text-slate-400">
          Negative importance means model performance
          improved slightly after shuffling a feature.
          It does not indicate a negative causal effect.
        </p>

        <div className="mt-5 flex gap-3 rounded-xl bg-violet-500/10 p-4">

          <ShieldCheck
            className="shrink-0 text-violet-400"
            size={20}
          />

          <p className="text-xs text-slate-300">
            {xai.note}
            {' Importance is estimated using '}
            {xai.repeats} repeated permutations.
          </p>

        </div>

      </section>

    </div>
  )
}
