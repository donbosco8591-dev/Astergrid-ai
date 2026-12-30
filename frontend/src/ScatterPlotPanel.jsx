import { useEffect, useState } from "react";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export default function ScatterPlotPanel({
  datasetId,
  numericColumns = [],
  filters,
}) {
  const [xColumn, setXColumn] = useState(
    numericColumns[0] || ""
  );

  const [yColumn, setYColumn] = useState(
    numericColumns[1] || ""
  );

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setData(null);
    setError("");

    if (!datasetId || !xColumn || !yColumn) {
      setLoading(false);
      return;
    }

    if (xColumn === yColumn) {
      setLoading(false);
      setError("Select two different numerical columns.");
      return;
    }

    const controller = new AbortController();

    async function loadScatter() {
      setLoading(true);

      try {
        const payload = {
          filters: filters || [],
          x_column: xColumn,
          y_column: yColumn,
        };

        const response = await fetch(
          `http://127.0.0.1:8000/api/dataset/${datasetId}/filtered-scatter`,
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
            result.detail || "Unable to load scatter plot."
          );
        }

        if (!controller.signal.aborted) {
          setData(result.scatter);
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

    loadScatter();

    return () => controller.abort();
  }, [datasetId, xColumn, yColumn, filters]);

  const selectStyle =
    "w-full rounded-lg border border-slate-700 bg-slate-900 p-3 text-white";

  return (
    <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <h2 className="text-xl font-semibold text-white">
        Relationship Analysis
      </h2>

      <p className="mt-1 text-sm text-slate-400">
        {filters?.length
          ? "Numerical relationships across matching records."
          : "Explore relationships between numerical variables."}
      </p>

      {numericColumns.length < 2 ? (
        <p className="mt-5 text-slate-400">
          At least two numerical columns are required.
        </p>
      ) : (
        <>
          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">

            <label className="text-sm text-slate-400">
              X-axis

              <select
                className={selectStyle}
                value={xColumn}
                onChange={(e) => setXColumn(e.target.value)}
              >
                {numericColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Y-axis

              <select
                className={selectStyle}
                value={yColumn}
                onChange={(e) => setYColumn(e.target.value)}
              >
                {numericColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </label>

          </div>

          {loading && (
            <p className="py-10 text-center text-violet-400">
              Analyzing numerical relationships...
            </p>
          )}

          {error && (
            <p className="mt-5 rounded-lg bg-red-950/30 p-4 text-red-400">
              {error}
            </p>
          )}

          {!loading && !error && data && (
            <>
              <div className="my-6 grid grid-cols-1 gap-4 sm:grid-cols-3">

                {[
                  ["Correlation", data.correlation ?? "N/A"],
                  ["Valid Records", data.valid_records],
                  ["Excluded Records", data.excluded_records],
                ].map(([label, value]) => (
                  <div
                    key={label}
                    className="rounded-xl border border-slate-800 bg-slate-900 p-4"
                  >
                    <p className="text-sm text-slate-400">
                      {label}
                    </p>

                    <p className="mt-2 text-2xl font-bold text-white">
                      {value}
                    </p>
                  </div>
                ))}

              </div>

              <div className="h-[350px] w-full">

                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart
                    margin={{
                      top: 20,
                      right: 20,
                      bottom: 30,
                      left: 25,
                    }}
                  >
                    <CartesianGrid
                      stroke="#334155"
                      strokeDasharray="3 3"
                    />

                    <XAxis
                      type="number"
                      dataKey="x"
                      name={data.x_column}
                      stroke="#94a3b8"
                      domain={["auto", "auto"]}
                      label={{
                        value: data.x_column,
                        position: "bottom",
                        fill: "#94a3b8",
                      }}
                    />

                    <YAxis
                      type="number"
                      dataKey="y"
                      name={data.y_column}
                      stroke="#94a3b8"
                      domain={["auto", "auto"]}
                      label={{
                        value: data.y_column,
                        angle: -90,
                        position: "insideLeft",
                        fill: "#94a3b8",
                      }}
                    />

                    <Tooltip
                      cursor={{ strokeDasharray: "3 3" }}
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        border: "1px solid #334155",
                        borderRadius: "10px",
                        color: "#ffffff",
                      }}
                      itemStyle={{ color: "#e2e8f0" }}
                    />

                    <Scatter
                      name="Records"
                      data={data.points}
                      fill="#a78bfa"
                      fillOpacity={0.75}
                      isAnimationActive={false}
                    />

                  </ScatterChart>
                </ResponsiveContainer>

              </div>

              <div className="mt-5 space-y-2 text-sm text-slate-400">

                <p>
                  Showing {data.displayed_points.toLocaleString()} of{" "}
                  {data.valid_records.toLocaleString()} valid records.
                </p>

                {data.sampled && (
                  <p className="text-amber-400">
                    Chart displays a reproducible sample of 2,000
                    records. Correlation uses all valid records.
                  </p>
                )}

                <p>
                  Identical points may overlap on the chart.
                </p>

                <p>
                  Correlation does not imply causation.
                </p>

              </div>
            </>
          )}
        </>
      )}

    </section>
  );
}