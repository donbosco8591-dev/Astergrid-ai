import CategoryTapBars from './CategoryTapBars.jsx'
import DatasetFilterPanel from "./DatasetFilterPanel.jsx";
import TrendAnalysisPanel from "./TrendAnalysisPanel.jsx";
import ScatterPlotPanel from "./ScatterPlotPanel.jsx";
import { useEffect, useState } from 'react'

import {
  BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer
} from 'recharts'

import {
  Database, Table2, ChartNoAxesCombined,
  Lightbulb, RefreshCw, CircleAlert
} from 'lucide-react'

const COLORS = [
  '#8b5cf6', '#6366f1', '#38bdf8',
  '#22c55e', '#f59e0b', '#ec4899',
  '#14b8a6', '#f97316'
]

const panel =
  'rounded-2xl border border-slate-800 bg-[#101827] p-6'

const tooltipStyle = {
  backgroundColor: '#0f172a',
  border: '1px solid #334155',
  borderRadius: '10px',
  color: '#ffffff'
}

function format(value) {
  if (value === null || value === undefined) return '—'

  return typeof value === 'number'
    ? value.toLocaleString(undefined, {
        maximumFractionDigits: 4
      })
    : String(value)
}

export default function AnalyticsDashboard({
  activeDataset
}) {

  return (
    <AnalyticsContent
      key={activeDataset?.dataset_id || "no-dataset"}
      activeDataset={activeDataset}
    />
  )
}

function AnalyticsContent({ activeDataset }) {
  const datasetId = activeDataset?.dataset_id

  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [numeric, setNumeric] = useState('')
  const [chartType, setChartType] = useState('bar')
  const [refresh, setRefresh] = useState(0)
  const [filters, setFilters] = useState([])
  const [summary, setSummary] = useState(null)

  function handleApplyFilters(nextFilters) {
    setLoading(true)
    setData(null)
    setSummary(null)
    setError('')
    setFilters(nextFilters)
  }

  useEffect(() => {

    const controller = new AbortController()

    setData(null)
    setSummary(null)
    setError('')
    setCategory('')
    setNumeric('')

    if (!datasetId) {
      setLoading(false)
      return
    }

    async function loadAnalytics() {

      setLoading(true)

      try {

        const response = await fetch(
          `http://127.0.0.1:8000/api/dataset/${encodeURIComponent(datasetId)}/filtered-analytics`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filters }),
            signal: controller.signal
          }
        )

        const result = await response.json()

        if (!response.ok || result.status !== 'success') {
          throw new Error(
            result.detail || 'Analytics request failed.'
          )
        }

        if (controller.signal.aborted) return

        setSummary(result)
        setData(result.analytics)

        if (!result.analytics) return

        setCategory(
          result.analytics.categorical_analysis[0]?.column || ''
        )

        setNumeric(
          result.analytics.distributions[0]?.column || ''
        )

      } catch (err) {

        if (!controller.signal.aborted) {
          setError(err.message)
        }

      } finally {

        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    loadAnalytics()

    return () => controller.abort()

  }, [datasetId, refresh, filters])


  if (!datasetId) {

    return (
      <div className={`${panel} py-16 text-center`}>
        <Database
          size={48}
          className="mx-auto mb-4 text-violet-400"
        />

        <h2 className="text-xl font-semibold">
          No active dataset
        </h2>

        <p className="mt-3 text-slate-400">
          Upload or load a dataset from Dataset Management.
        </p>
      </div>
    )
  }


  return (
    <div className="space-y-6">

      <DatasetFilterPanel
        key={datasetId}
        datasetId={datasetId}
        onApply={handleApplyFilters}
        loading={loading}
        summary={summary}
      />

      {loading ? (
        <div className={`${panel} py-16 text-center`}>
          <RefreshCw
            size={32}
            className="mx-auto mb-4 animate-spin text-violet-400"
          />
          <p>Calculating analytics...</p>
        </div>
      ) : error ? (
        <div className={panel}>
          <CircleAlert className="mb-3 text-red-400" />
          <p role="alert" className="text-red-400">{error}</p>
          <button
            onClick={() => setRefresh(v => v + 1)}
            className="mt-4 rounded-xl bg-violet-600 px-4 py-2"
          >
            Retry
          </button>
        </div>
      ) : data ? (
        <AnalyticsResults
          data={data}
          datasetId={datasetId}
          activeDataset={activeDataset}
          filters={filters}
          category={category}
          setCategory={setCategory}
          numeric={numeric}
          setNumeric={setNumeric}
          chartType={chartType}
          setChartType={setChartType}
          setRefresh={setRefresh}
        />
      ) : summary?.filtered_records === 0 ? (
        <div className={`${panel} py-16 text-center`}>
          <Database
            size={40}
            className="mx-auto mb-4 text-violet-400"
          />
          <h2 className="text-xl font-semibold">
            No matching records
          </h2>
          <p className="mt-3 text-slate-400">
            Adjust or reset your filters to continue.
          </p>
        </div>
      ) : null}

    </div>
  )
}

function AnalyticsResults({
  data,
  datasetId,
  activeDataset,
  filters,
  category,
  setCategory,
  numeric,
  setNumeric,
  chartType,
  setChartType,
  setRefresh
}) {

  const statistics = data.statistics || []

  const categories = data.categorical_analysis || []

  const distributions = data.distributions || []

  const correlations = data.correlations || {
    columns: [],
    matrix: [],
    relationships: []
  }

  const selectedCategory = categories.find(
    item => item.column === category
  )

  const selectedDistribution = distributions.find(
    item => item.column === numeric
  )

  const categoryData = [
    ...(selectedCategory?.categories || [])
  ]

  if (selectedCategory?.other_count > 0) {
    categoryData.push({
      category: 'Other categories (grouped)',
      count: selectedCategory.other_count
    })
  }

  const histogramData =
    selectedDistribution?.bins.map(bin => ({
      range: `${format(bin.lower)} – ${format(bin.upper)}`,
      count: bin.count
    })) || []


  const metrics = [
    {
      name: 'Total Records',
      value: data.total_records,
      icon: Database
    },
    {
      name: 'Total Columns',
      value: data.total_columns,
      icon: Table2
    },
    {
      name: 'Analyzed Numeric Columns',
      value: statistics.length,
      icon: ChartNoAxesCombined
    },
    {
      name: 'Analyzed Categories',
      value: categories.length,
      icon: ChartNoAxesCombined
    }
  ]


  return (

    <div className="space-y-6">

      {/* Header */}

      <section className={panel}>

        <div className="flex flex-wrap items-center justify-between gap-4">

          <div>
            <h2 className="text-2xl font-bold">
              Advanced Data Analytics
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              {filters.length
                ? 'Discover patterns across matching records.'
                : 'Discover patterns across your complete dataset.'}
            </p>

            <p className="mt-3 text-sm text-violet-400">
              Active dataset: {activeDataset.filename}
            </p>
          </div>

          <button
            onClick={() => setRefresh(v => v + 1)}
            className="flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800"
          >
            <RefreshCw size={16} />
            Refresh Analytics
          </button>

        </div>

      </section>


      {/* Overview Cards */}

      <section className="ag-metric-grid grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map(({ name, value, icon: Icon }) => (

          <div key={name} className={panel}>

            <Icon
              size={24}
              className="mb-4 text-violet-400"
            />

            <p className="text-sm text-slate-400">
              {name}
            </p>

            <h3 className="mt-2 text-3xl font-bold">
              {format(value)}
            </h3>

          </div>

        ))}

      </section>


      {/* Automatic Insights */}

      <section className={panel}>

        <h3 className="flex items-center gap-2 text-lg font-semibold">

          <Lightbulb
            size={22}
            className="text-amber-400"
          />

          Automatic Statistical Insights

        </h3>

        <p className="mt-2 text-xs text-slate-500">
          Findings generated from statistical calculations.
        </p>

        <div className="mt-5 space-y-3">

          {(data.insights || []).map((item, i) => (

            <div
              key={i}
              className="rounded-xl border border-slate-800 bg-slate-900 p-4"
            >

              <span className={
                item.type === 'warning'
                  ? 'text-amber-400'
                  : 'text-violet-400'
              }>
                ●
              </span>

              <span className="ml-3 text-sm text-slate-300">
                {item.message}
              </span>

            </div>

          ))}

        </div>

      </section>


      {/* Interactive Charts */}

      <section className="grid gap-5 xl:grid-cols-2">

        {/* Category Chart */}

        <div className={`${panel} min-w-0`}>

          <h3 className="text-lg font-semibold">
            Category Distribution
          </h3>

          <div className="mt-4 flex flex-wrap gap-3">

            <select
              aria-label="Category column"
              value={category}
              onChange={e => setCategory(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-sm"
            >

              {categories.map(item => (
                <option
                  key={item.column}
                  value={item.column}
                >
                  {item.column}
                </option>
              ))}

            </select>

            <select
              aria-label="Chart type"
              value={chartType}
              onChange={e => setChartType(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-sm"
            >
              <option value="bar">Bar Chart</option>
              <option value="pie">Pie Chart</option>
            </select>

          </div>

          <div className="ag-has-tap-chart mt-5 h-72">

            {!categoryData.length ? (

              <p className="text-sm text-slate-500">
                No categorical data available.
              </p>

            ) : (

              <CategoryTapBars type={chartType} data={categoryData} colors={COLORS}
                column={category} dataset={activeDataset?.dataset_id}>
              <ResponsiveContainer width="100%" height="100%">

                {chartType === 'bar' ? (

                  <BarChart data={categoryData}>

                    <CartesianGrid
                      stroke="#263244"
                      strokeDasharray="3 3"
                    />

                    <XAxis
                      dataKey="category"
                      stroke="#94a3b8"
                      fontSize={11}
                    />

                    <YAxis
                      stroke="#94a3b8"
                      allowDecimals={false}
                    />

                    <Tooltip contentStyle={tooltipStyle} />

                    <Bar
                      dataKey="count"
                      name="Records"
                      radius={[6, 6, 0, 0]}
                    >
                      {categoryData.map((_, i) => (
                        <Cell
                          key={i}
                          fill={COLORS[i % COLORS.length]}
                        />
                      ))}
                    </Bar>

                  </BarChart>

                ) : (

                  <PieChart>

                    <Pie
                      data={categoryData}
                      dataKey="count"
                      nameKey="category"
                      innerRadius={45}
                      outerRadius={90}
                      paddingAngle={2}
                    >

                      {categoryData.map((_, i) => (
                        <Cell
                          key={i}
                          fill={COLORS[i % COLORS.length]}
                        />
                      ))}

                    </Pie>

                    <Tooltip contentStyle={tooltipStyle} />

                  </PieChart>

                )}

              </ResponsiveContainer>
              </CategoryTapBars>

            )}

          </div>

          {selectedCategory && (
            <p className="mt-3 text-sm text-slate-400">
              Most frequent category: {selectedCategory.most_common}
              {' · '}
              Valid records: {selectedCategory.valid_records}
            </p>
          )}

        </div>


        {/* Histogram */}

        <div className={`${panel} min-w-0`}>

          <h3 className="text-lg font-semibold">
            Numerical Distribution
          </h3>

          <select
            aria-label="Numerical column"
            value={numeric}
            onChange={e => setNumeric(e.target.value)}
            className="mt-4 rounded-lg border border-slate-700 bg-slate-900 p-2 text-sm"
          >

            {distributions.map(item => (
              <option
                key={item.column}
                value={item.column}
              >
                {item.column}
              </option>
            ))}

          </select>

          <div className="ag-has-tap-chart mt-5 h-72">

            {histogramData.length ? (

              <CategoryTapBars type="bar"
                  data={histogramData.map(item => ({ category: item.range, count: item.count }))}
                  colors={['#38bdf8']} column={numeric} dataset={activeDataset?.dataset_id}>
                  <ResponsiveContainer width="100%" height="100%">

                <BarChart data={histogramData} barCategoryGap={0}>

                  <CartesianGrid
                    stroke="#263244"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="range"
                    stroke="#94a3b8"
                    fontSize={10}
                    tick={false}
                  />

                  <YAxis
                    stroke="#94a3b8"
                    allowDecimals={false}
                  />

                  <Tooltip contentStyle={tooltipStyle} />

                  <Bar
                    dataKey="count"
                    name="Frequency"
                    fill="#38bdf8"
                    stroke="#101827"
                  />

                </BarChart>

              </ResponsiveContainer>
                </CategoryTapBars>

            ) : (

              <p className="text-sm text-slate-500">
                No numerical data available.
              </p>

            )}

          </div>

          <p className="ag-histogram-note mt-3 text-xs text-slate-500">
            Hover over a bar to inspect its value range and frequency.
          </p>

        </div>

      </section>


      {/* Descriptive Statistics */}

      <section className={panel}>

        <h3 className="text-lg font-semibold">
          Descriptive Statistics
        </h3>

        <div className="mt-5 overflow-x-auto ag-swipe-table" tabIndex={0} aria-label="Descriptive Statistics table, horizontally scrollable">
          <p className="ag-swipe-note">Swipe sideways to see more columns.</p>

          <table className="w-full whitespace-nowrap text-left text-sm">

            <thead className="bg-slate-800 text-slate-300">

              <tr>

                {[
                  'Column', 'Count', 'Mean', 'Median',
                  'Std Dev', 'Variance', 'Min',
                  'Max', 'Sum', 'Q1', 'Q3', 'Skewness'
                ].map(name => (
                  <th key={name} className="p-3">
                    {name}
                  </th>
                ))}

              </tr>

            </thead>

            <tbody>

              {statistics.map(item => (

                <tr
                  key={item.column}
                  className="border-b border-slate-800 hover:bg-slate-900"
                >

                  {[
                    item.column, item.count,
                    item.mean, item.median,
                    item.std, item.variance,
                    item.minimum, item.maximum,
                    item.sum, item.q1,
                    item.q3, item.skewness
                  ].map((value, i) => (

                    <td key={i} className="p-3">
                      {format(value)}
                    </td>

                  ))}

                </tr>

              ))}

            </tbody>

          </table>

          {!statistics.length && (
            <p className="mt-4 text-sm text-slate-500">
              No numerical statistics available.
            </p>
          )}

        </div>

      </section>


      {/* Correlation Heatmap */}

      <section className={panel}>

        <h3 className="text-lg font-semibold">
          Correlation Heatmap
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          Pearson correlation between numerical columns.
        </p>

        {correlations.matrix.length ? (

          <div className="mt-5 overflow-x-auto ag-swipe-table" tabIndex={0} aria-label="Correlation Heatmap table, horizontally scrollable">
          <p className="ag-swipe-note">Swipe sideways to see more columns.</p>

            <table className="border-separate border-spacing-1 text-sm">

              <thead>
                <tr>
                  <th />

                  {correlations.columns.map(column => (
                    <th key={column} className="p-3">
                      {column}
                    </th>
                  ))}

                </tr>
              </thead>

              <tbody>

                {correlations.matrix.map((row, i) => (

                  <tr key={i}>

                    <th className="whitespace-nowrap p-3 text-left">
                      {correlations.columns[i]}
                    </th>

                    {row.map((value, j) => (

                      <td
                        key={j}
                        title={`${correlations.columns[i]} / ${correlations.columns[j]}: ${format(value)}`}
                        className="min-w-20 rounded-lg p-4 text-center font-semibold"
                        style={{
                          backgroundColor:
                            value == null
                              ? '#334155'
                              : value < 0
                              ? `rgba(239,68,68,${0.12 + Math.abs(value) * 0.7})`
                              : `rgba(34,197,94,${0.12 + value * 0.7})`
                        }}
                      >

                        {value == null
                          ? '—'
                          : value.toFixed(2)}

                      </td>

                    ))}

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        ) : (

          <p className="mt-4 text-sm text-slate-500">
            At least two numerical columns are required.
          </p>

        )}

        <div className="mt-5 flex flex-wrap gap-5 text-xs">

          <span className="text-emerald-400">
            ● Positive correlation
          </span>

          <span className="text-red-400">
            ● Negative correlation
          </span>

          <span className="text-slate-400">
            ● Undefined
          </span>

        </div>

        <p className="mt-4 text-xs text-slate-500">
          Correlation does not imply causation.
          Identifier columns may not represent meaningful relationships.
        </p>

      </section>


      {/* Correlation Relationships */}

      <section className={panel}>

        <h3 className="text-lg font-semibold">
          Feature Relationships
        </h3>

        <div className="mt-5 overflow-x-auto">

          <table className="w-full whitespace-nowrap text-left text-sm">

            <thead className="bg-slate-800">

              <tr>

                {[
                  'Feature 1', 'Feature 2',
                  'Correlation', 'Strength',
                  'Direction', 'Paired Records'
                ].map(name => (
                  <th key={name} className="p-3">
                    {name}
                  </th>
                ))}

              </tr>

            </thead>

            <tbody>

              {correlations.relationships.map((item, i) => (

                <tr
                  key={i}
                  className="border-b border-slate-800"
                >

                  <td className="p-3">{item.column_1}</td>
                  <td className="p-3">{item.column_2}</td>
                  <td className="p-3">{format(item.correlation)}</td>
                  <td className="p-3">{item.strength}</td>
                  <td className="p-3">{item.direction}</td>
                  <td className="p-3">{item.paired_records}</td>

                </tr>

              ))}

            </tbody>

          </table>

          {!correlations.relationships.length && (
            <p className="mt-4 text-sm text-slate-500">
              No valid correlation relationships found.
            </p>
          )}

        </div>

      </section>

    
      
      <TrendAnalysisPanel
        key={`trend-${datasetId}-${JSON.stringify(filters)}`}
        datasetId={datasetId}
        filters={filters}
        numericColumns={data.statistics.map(
          item => item.column
        )}
      />

      <ScatterPlotPanel
        key={`scatter-${datasetId}-${JSON.stringify(filters)}`}
        datasetId={datasetId}
        filters={filters}
        numericColumns={data.statistics.map(
          item => item.column
        )}
      />

    </div>

  )
}