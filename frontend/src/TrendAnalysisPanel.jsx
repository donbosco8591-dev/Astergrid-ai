import { useEffect, useState } from "react";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export default function TrendAnalysisPanel({
  datasetId,
  numericColumns = [],
  filters,
}) {
  const [dateColumns, setDateColumns] = useState([]);
  const [dateColumn, setDateColumn] = useState("");
  const [valueColumn, setValueColumn] = useState(
    numericColumns.includes("Revenue")
      ? "Revenue"
      : numericColumns[0] || ""
  );

  const [frequency, setFrequency] = useState("monthly");
  const [aggregation, setAggregation] = useState("sum");

  const [data, setData] = useState(null);
  const [detecting, setDetecting] = useState(true);
  const [loading, setLoading] = useState(false);
  const [dateError, setDateError] = useState("");
  const [error, setError] = useState("");

  const base =
    `http://127.0.0.1:8000/api/dataset/${datasetId}`;

  // Detect available date columns
  useEffect(() => {
    if (!datasetId) return;

    const controller = new AbortController();

    async function detectDates() {
      setDetecting(true);
      setDateError("");
      setDateColumns([]);
      setDateColumn("");
      setData(null);

      try {
        const response = await fetch(
          `${base}/date-columns`,
          { signal: controller.signal }
        );

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            result.detail || "Date detection failed."
          );
        }

        if (!controller.signal.aborted) {
          setDateColumns(result.date_columns);
          setDateColumn(result.date_columns[0] || "");
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setDateError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setDetecting(false);
        }
      }
    }

    detectDates();

    return () => controller.abort();
  }, [datasetId, base]);

  // Load trend analysis
  useEffect(() => {
    setData(null);
    setError("");

    if (!datasetId || !dateColumn || !valueColumn) {
      setLoading(false);
      return;
    }

    const controller = new AbortController();

    async function loadTrend() {
      setLoading(true);

      try {
        const payload = {
          filters: filters || [],
          date_column: dateColumn,
          value_column: valueColumn,
          frequency,
          aggregation,
        };

        const response = await fetch(
          `${base}/filtered-trend`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(payload),
            signal: controller.signal
          }
        );

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            result.detail || "Trend analysis failed."
          );
        }

        if (!controller.signal.aborted) {
          setData(result.trend);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadTrend();

    return () => controller.abort();
  }, [
    datasetId,
    base,
    dateColumn,
    valueColumn,
    frequency,
    aggregation,
    filters,
  ]);

  const selectStyle =
    "mt-2 w-full rounded-lg border border-slate-700 bg-slate-900 p-3 text-white";

  const formatNumber = (value) =>
    value == null
      ? "N/A"
      : Number(value).toLocaleString(undefined, {
          maximumFractionDigits: 4,
        });

  return (
    <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <h2 className="text-xl font-semibold text-white">
        Time Series & Trend Analysis
      </h2>

      <p className="mt-1 text-sm text-slate-400">
        {filters?.length
          ? "Historical trends across matching records."
          : "Explore historical performance and growth over time."}
      </p>

      {detecting ? (
        <p className="py-8 text-center text-violet-400">
          Detecting date columns...
        </p>
      ) : dateError ? (
        <p className="mt-5 text-red-400">
          {dateError}
        </p>
      ) : dateColumns.length === 0 ? (
        <div className="mt-5 rounded-xl border border-slate-700 bg-slate-900 p-5">
          <p className="font-medium text-white">
            No date columns detected
          </p>

          <p className="mt-2 text-sm text-slate-400">
            Upload a dataset containing valid dates to
            enable time series analysis.
          </p>
        </div>
      ) : numericColumns.length === 0 ? (
        <p className="mt-5 text-slate-400">
          At least one numerical column is required.
        </p>
      ) : (
        <>
          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">

            <label className="text-sm text-slate-400">
              Date Column

              <select
                className={selectStyle}
                value={dateColumn}
                onChange={(e) => setDateColumn(e.target.value)}
              >
                {dateColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Numerical Column

              <select
                className={selectStyle}
                value={valueColumn}
                onChange={(e) => setValueColumn(e.target.value)}
              >
                {numericColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Time Frequency

              <select
                className={selectStyle}
                value={frequency}
                onChange={(e) => setFrequency(e.target.value)}
              >
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="yearly">Yearly</option>
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Aggregation

              <select
                className={selectStyle}
                value={aggregation}
                onChange={(e) => setAggregation(e.target.value)}
              >
                <option value="sum">Sum</option>
                <option value="mean">Average</option>
                <option value="count">Valid Value Count</option>
              </select>
            </label>

          </div>

          {loading && (
            <p className="py-10 text-center text-violet-400">
              Analyzing historical trends...
            </p>
          )}

          {error && (
            <p className="mt-5 rounded-lg bg-red-950/30 p-4 text-red-400">
              {error}
            </p>
          )}

          {!loading && !error && data && (
            <>
              <div className="my-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <p className="text-sm text-slate-400">
                    Growth
                  </p>

                  <p className={`mt-2 text-2xl font-bold ${
                    data.growth_percentage == null
                      ? "text-white"
                      : data.growth_percentage >= 0
                      ? "text-emerald-400"
                      : "text-red-400"
                  }`}>
                    {data.growth_percentage == null
                      ? "N/A"
                      : `${data.growth_percentage > 0 ? "+" : ""}${data.growth_percentage}%`}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <p className="text-sm text-slate-400">
                    Valid Records
                  </p>

                  <p className="mt-2 text-2xl font-bold text-white">
                    {formatNumber(data.valid_records)} /{" "}
                    {formatNumber(data.total_records)}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <p className="text-sm text-slate-400">
                    Highest Period
                  </p>

                  <p className="mt-2 text-xl font-bold text-emerald-400">
                    {formatNumber(data.highest_value)}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    {data.highest_period}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <p className="text-sm text-slate-400">
                    Lowest Period
                  </p>

                  <p className="mt-2 text-xl font-bold text-white">
                    {formatNumber(data.lowest_value)}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    {data.lowest_period}
                  </p>
                </div>

              </div>

              <div className="h-[350px] w-full">

                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={data.points}
                    margin={{
                      top: 15,
                      right: 20,
                      bottom: 20,
                      left: 15,
                    }}
                  >
                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                    />

                    <XAxis
                      dataKey="period"
                      stroke="#94a3b8"
                      minTickGap={25}
                    />

                    <YAxis
                      stroke="#94a3b8"
                      tickFormatter={formatNumber}
                      width={85}
                    />

                    <Tooltip
                      formatter={(value) => [
                        formatNumber(value),
                        `${data.aggregation} of ${data.value_column}`,
                      ]}
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        border: "1px solid #334155",
                        borderRadius: "10px",
                        color: "#ffffff",
                      }}
                      itemStyle={{ color: "#a78bfa" }}
                    />

                    <Line
                      type="linear"
                      dataKey="value"
                      stroke="#a78bfa"
                      strokeWidth={3}
                      dot={data.points.length <= 60}
                      activeDot={{ r: 6 }}
                      isAnimationActive={false}
                    />

                  </LineChart>
                </ResponsiveContainer>

              </div>

              <div className="mt-5 space-y-2 text-sm text-slate-400">

                <p>
                  Analyzed {formatNumber(data.total_periods)}{" "}
                  observed time periods.
                </p>

                <p>
                  Excluded records:{" "}
                  {formatNumber(data.excluded_records)}
                </p>

                <p>
                  Growth compares the first and last observed
                  periods, not necessarily consecutive periods.
                </p>

                <p>
                  Missing time periods are omitted, not treated
                  as zero. The chart connects observed periods
                  using equally spaced labels.
                </p>

                <p>
                  Dates are grouped in UTC. Incomplete periods
                  may affect comparisons.
                </p>

              </div>
            </>
          )}
        </>
      )}

    </section>
  );
}