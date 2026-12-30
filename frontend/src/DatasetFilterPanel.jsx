import { useEffect, useState } from "react";
import {
  SlidersHorizontal,
  RotateCcw,
  Filter,
  CircleAlert
} from "lucide-react";

export default function DatasetFilterPanel({
  datasetId,
  onApply,
  loading = false,
  summary = null
}) {
  const [options, setOptions] = useState([]);
  const [draft, setDraft] = useState({});
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    setOptions([]);
    setDraft({});
    setError("");
    setFetching(true);

    fetch(
      `http://127.0.0.1:8000/api/dataset/${datasetId}/filter-options`,
      { signal: controller.signal }
    )
      .then(async (response) => {
        const result = await response.json();

        if (!response.ok) {
          throw new Error("Unable to load filters.");
        }

        setOptions(result.options);
      })
      .catch((err) => {
        if (err.name !== "AbortError") {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setFetching(false);
        }
      });

    return () => controller.abort();
  }, [datasetId]);

  function updateFilter(column, field, value) {
    setDraft((previous) => ({
      ...previous,
      [column]: {
        ...previous[column],
        [field]: value
      }
    }));
  }

  function toggleCategory(column, value) {
    setDraft((previous) => {
      const selected = previous[column]?.values || [];

      return {
        ...previous,
        [column]: {
          ...previous[column],
          values: selected.includes(value)
            ? selected.filter((item) => item !== value)
            : [...selected, value]
        }
      };
    });
  }

  function applyFilters() {
    const filters = [];

    setError("");

    for (const option of options) {
      const current = draft[option.column] || {};

      if (option.type === "categorical") {
        if (current.values?.length) {
          filters.push({
            column: option.column,
            type: "categorical",
            values: current.values
          });
        }
      }

      if (option.type === "numeric") {
        const minimum =
          current.minimum === "" ||
          current.minimum === undefined
            ? null
            : Number(current.minimum);

        const maximum =
          current.maximum === "" ||
          current.maximum === undefined
            ? null
            : Number(current.maximum);

        if (
          (minimum !== null && !Number.isFinite(minimum)) ||
          (maximum !== null && !Number.isFinite(maximum))
        ) {
          setError(`Invalid numerical range: ${option.column}`);
          return;
        }

        if (
          minimum !== null &&
          maximum !== null &&
          minimum > maximum
        ) {
          setError(`Invalid range for ${option.column}`);
          return;
        }

        if (minimum !== null || maximum !== null) {
          filters.push({
            column: option.column,
            type: "numeric",
            minimum,
            maximum
          });
        }
      }

      if (option.type === "date") {
        const start = current.start || null;
        const end = current.end || null;

        if (start && end && start > end) {
          setError(`Invalid date range for ${option.column}`);
          return;
        }

        if (start || end) {
          filters.push({
            column: option.column,
            type: "date",
            start,
            end
          });
        }
      }
    }

    onApply(filters);
  }

  function resetFilters() {
    setDraft({});
    setError("");
    onApply([]);
  }

  const inputClass =
    "w-full rounded-lg border border-slate-700 " +
    "bg-slate-900 px-3 py-2 text-sm text-white " +
    "outline-none focus:border-violet-500";

  return (
    <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <div className="mb-2 flex items-center gap-3">
        <SlidersHorizontal
          size={22}
          className="text-violet-400"
        />

        <h2 className="text-lg font-semibold text-white">
          Interactive Dataset Filters
        </h2>
      </div>

      <p className="mb-6 text-sm text-slate-400">
        Explore specific segments of your dataset without
        modifying the original records.
      </p>

      {fetching && (
        <p className="text-sm text-slate-400">
          Loading available filters...
        </p>
      )}

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg bg-red-500/10 p-3 text-sm text-red-400">
          <CircleAlert size={18} />
          {error}
        </div>
      )}

      {!fetching && options.length === 0 && (
        <p className="text-sm text-slate-400">
          No supported filter columns found.
        </p>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">

        {options.map((option) => (
          <div
            key={option.column}
            className="min-w-0 rounded-xl border border-slate-800 bg-slate-900/50 p-4"
          >
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="break-all text-sm font-semibold text-white">
                {option.column}
              </h3>

              <span className="text-xs capitalize text-violet-400">
                {option.type}
              </span>
            </div>

            {option.type === "categorical" && (
              <div className="max-h-36 space-y-2 overflow-y-auto">

                {option.values.map((value) => (
                  <label
                    key={value}
                    className="flex cursor-pointer items-center gap-2 text-sm text-slate-300"
                  >
                    <input
                      type="checkbox"
                      className="accent-violet-500"
                      checked={
                        draft[option.column]?.values?.includes(value)
                        || false
                      }
                      onChange={() =>
                        toggleCategory(option.column, value)
                      }
                    />

                    <span className="break-all">{value}</span>
                  </label>
                ))}

              </div>
            )}

            {option.type === "numeric" && (
              <div className="space-y-3">

                <input
                  type="number"
                  step="any"
                  placeholder={`Min: ${option.minimum}`}
                  className={inputClass}
                  value={draft[option.column]?.minimum ?? ""}
                  onChange={(event) =>
                    updateFilter(
                      option.column,
                      "minimum",
                      event.target.value
                    )
                  }
                />

                <input
                  type="number"
                  step="any"
                  placeholder={`Max: ${option.maximum}`}
                  className={inputClass}
                  value={draft[option.column]?.maximum ?? ""}
                  onChange={(event) =>
                    updateFilter(
                      option.column,
                      "maximum",
                      event.target.value
                    )
                  }
                />

              </div>
            )}

            {option.type === "date" && (
              <div className="space-y-3">

                <label className="block text-xs text-slate-400">
                  Start Date
                </label>

                <input
                  type="date"
                  className={inputClass}
                  value={draft[option.column]?.start || ""}
                  onChange={(event) =>
                    updateFilter(
                      option.column,
                      "start",
                      event.target.value
                    )
                  }
                />

                <label className="block text-xs text-slate-400">
                  End Date
                </label>

                <input
                  type="date"
                  className={inputClass}
                  value={draft[option.column]?.end || ""}
                  onChange={(event) =>
                    updateFilter(
                      option.column,
                      "end",
                      event.target.value
                    )
                  }
                />

              </div>
            )}

          </div>
        ))}

      </div>

      <p className="mt-4 text-xs text-slate-400">
        Selected values within a category use OR logic.
        Filters across different columns use AND logic.
        Date ranges are evaluated in UTC.
      </p>

      <div className="mt-6 flex flex-wrap gap-3">

        <button
          type="button"
          onClick={applyFilters}
          disabled={loading || fetching || !options.length}
          className="flex items-center gap-2 rounded-lg bg-violet-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-violet-500 disabled:opacity-50"
        >
          <Filter size={16} />
          {loading ? "Applying..." : "Apply Filters"}
        </button>

        <button
          type="button"
          onClick={resetFilters}
          disabled={loading || fetching}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-5 py-2.5 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50"
        >
          <RotateCcw size={16} />
          Reset Filters
        </button>

      </div>

      {summary && (
        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-3">

          {[
            ["Original Records", summary.original_records],
            ["Matching Records", summary.filtered_records],
            ["Excluded Records", summary.excluded_records]
          ].map(([label, value]) => (
            <div
              key={label}
              className="rounded-xl border border-slate-800 bg-slate-900 p-4"
            >
              <p className="text-xs text-slate-400">
                {label}
              </p>

              <p className="mt-2 text-2xl font-semibold text-white">
                {Number(value).toLocaleString()}
              </p>
            </div>
          ))}

        </div>
      )}

    </section>
  );
}