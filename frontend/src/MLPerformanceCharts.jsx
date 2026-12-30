import {
  BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, Cell
} from 'recharts'

import { ChartNoAxesCombined } from 'lucide-react'

const panel = 'rounded-2xl border border-slate-800 bg-[#101827] p-6'

const tooltipStyle = {
  backgroundColor: '#101827',
  border: '1px solid #334155',
  borderRadius: '10px',
  color: '#e2e8f0'
}

export default function MLPerformanceCharts({ report }) {

  if (!report) return null

  const classification =
    report.problem_type === 'classification'

  const scale = classification ? 100 : 1

  const comparison = [
    ...report.model_comparison.map(m => ({
      name: m.model,
      score: m.cv_mean * scale
    })),
    {
      name: 'Baseline',
      score: report.baseline_cv_score * scale
    }
  ]

  const metrics = classification
    ? ['accuracy', 'precision', 'recall', 'f1_score']
    : ['mae', 'rmse']

  const performance = metrics.map(key => ({
    name: key.replaceAll('_', ' ').toUpperCase(),
    model: report.test_metrics[key] * scale,
    baseline: report.baseline_test_metrics[key] * scale
  }))

  const matrix = report.test_metrics.confusion_matrix
  const labels = report.test_metrics.class_labels

  const maxCount = matrix
    ? Math.max(1, ...matrix.flat())
    : 1

  function format(value) {
    return Number(value).toLocaleString('en-IN', {
      maximumFractionDigits: 2
    }) + (classification ? '%' : '')
  }

  return (
    <div className="space-y-6">

      <section className={panel}>

        <h3 className="flex items-center gap-2 text-lg font-semibold">
          <ChartNoAxesCombined className="text-violet-400"/>
          Model Comparison
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          {report.selection_metric} ·
          {classification
            ? ' Higher is better'
            : ' Lower is better'}
        </p>

        <div className="mt-6 h-80 w-full">

          <ResponsiveContainer width="100%" height="100%">

            <BarChart
              data={comparison}
              layout="vertical"
              margin={{left: 15, right: 25}}
            >

              <CartesianGrid
                stroke="#253247"
                strokeDasharray="3 3"
              />

              <XAxis
                type="number"
                domain={classification ? [0,100] : [0,'auto']}
                tick={{fill:'#94a3b8', fontSize:12}}
                tickFormatter={format}
              />

              <YAxis
                type="category"
                dataKey="name"
                width={135}
                tick={{fill:'#cbd5e1', fontSize:12}}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                itemStyle={{color:'#e2e8f0'}}
                formatter={format}
                cursor={{fill:'#1e293b'}}
              />

              <Bar
                dataKey="score"
                name={report.selection_metric}
                radius={[0,6,6,0]}
                barSize={30}
              >

                {comparison.map(item => (
                  <Cell
                    key={item.name}
                    fill={
                      item.name === report.best_model
                        ? '#10b981'
                        : item.name === 'Baseline'
                        ? '#64748b'
                        : '#8b5cf6'
                    }
                  />
                ))}

              </Bar>

            </BarChart>

          </ResponsiveContainer>

        </div>

      </section>

      <section className={panel}>

        <h3 className="text-lg font-semibold">
          Selected Model vs Baseline
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          Performance on the held-out test dataset.
          {!classification && ' Lower error is better.'}
        </p>

        <div className="mt-6 h-80 w-full">

          <ResponsiveContainer width="100%" height="100%">

            <BarChart data={performance}>

              <CartesianGrid
                stroke="#253247"
                strokeDasharray="3 3"
              />

              <XAxis
                dataKey="name"
                tick={{fill:'#cbd5e1',fontSize:12}}
              />

              <YAxis
                domain={classification ? [0,100] : [0,'auto']}
                tick={{fill:'#94a3b8',fontSize:12}}
                tickFormatter={format}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                itemStyle={{color:'#e2e8f0'}}
                formatter={format}
                cursor={{fill:'#1e293b'}}
              />

              <Legend/>

              <Bar
                dataKey="model"
                name="Selected Model"
                fill="#8b5cf6"
                radius={[5,5,0,0]}
              />

              <Bar
                dataKey="baseline"
                name="Baseline"
                fill="#64748b"
                radius={[5,5,0,0]}
              />

            </BarChart>

          </ResponsiveContainer>

        </div>

      </section>

      {classification && matrix && labels && (

        <section className={panel}>

          <h3 className="text-lg font-semibold">
            Confusion Matrix
          </h3>

          <p className="mt-2 text-sm text-slate-400">
            Rows represent actual classes.
            Columns represent predicted classes.
            Diagonal cells represent correct predictions.
          </p>

          <div className="mt-6 overflow-x-auto">

            <table className="mx-auto border-separate border-spacing-2 text-center text-sm">

              <thead>
                <tr>
                  <th className="p-3 text-slate-400">
                    Actual / Predicted
                  </th>

                  {labels.map(label => (
                    <th key={label} className="p-3">
                      {label}
                    </th>
                  ))}

                </tr>
              </thead>

              <tbody>

                {matrix.map((row,i) => (
                  <tr key={i}>

                    <th className="p-3">
                      {labels[i]}
                    </th>

                    {row.map((count,j) => (

                      <td
                        key={j}
                        className="min-w-20 rounded-lg p-5 text-lg font-bold text-white"
                        style={{
                          backgroundColor: i === j
                            ? `rgba(16,185,129,${0.15 + 0.75*count/maxCount})`
                            : `rgba(239,68,68,${0.12 + 0.75*count/maxCount})`
                        }}
                      >
                        {count}
                      </td>

                    ))}

                  </tr>
                ))}

              </tbody>

            </table>

          </div>

          <div className="mt-5 flex justify-center gap-5 text-xs">

            <span className="text-emerald-400">
              ● Correct predictions
            </span>

            <span className="text-red-400">
              ● Incorrect predictions
            </span>

          </div>

        </section>

      )}

    </div>
  )
}
