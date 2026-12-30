
export default function ExcelFormulaIntegrity({ dataset }) {

  if (!dataset?.filename?.toLowerCase().endsWith('.xlsx')) {
    return null
  }

  const report = dataset.formula_report

  if (!report) {
    return (
      <section className="rounded-2xl border border-slate-700 bg-slate-900 p-4">
        <h3 className="font-semibold">Excel Formula Integrity</h3>
        <p className="mt-2 text-sm text-slate-400">
          Formula inspection is unavailable for this saved dataset.
          Upload the original workbook again to inspect formula results.
        </p>
      </section>
    )
  }

  if (report.formula_count === 0) return null

  const incomplete =
    report.missing_count > 0 || report.error_count > 0

  const metrics = [
    ['Total formulas', report.formula_count, 'text-slate-100'],
    ['Saved results', report.cached_count, 'text-emerald-400'],
    ['Missing results', report.missing_count, 'text-amber-400'],
    ['Calculation errors', report.error_count, 'text-red-400']
  ]

  return (
    <section
      role={incomplete ? 'alert' : 'region'}
      aria-label="Excel Formula Integrity"
      className={
        'rounded-2xl border bg-[#101827] p-5 ' +
        (incomplete ? 'border-amber-500/50' : 'border-slate-700')
      }
    >
      <h3 className="text-lg font-semibold">
        Excel Formula Integrity
      </h3>

      <p className="mt-1 break-all text-xs text-slate-400">
        {dataset.filename} · {dataset.sheet_name}
      </p>

      {incomplete && (
        <p className="mt-3 font-semibold text-amber-400">
          Analysis may be incomplete
        </p>
      )}

      <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metrics.map(([label, value, color]) => (
          <div key={label} className="rounded-xl bg-slate-900 p-4">
            <p className="text-xs text-slate-400">{label}</p>
            <p className={'mt-2 text-2xl font-bold ' + color}>
              {value.toLocaleString()}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-4 space-y-2">
        {report.warnings.map((warning, index) => (
          <p key={index} className="text-sm text-slate-300">
            {warning}
          </p>
        ))}
      </div>

      {report.missing_examples.length > 0 && (
        <p className="mt-3 text-xs text-amber-400">
          Missing result examples: {report.missing_examples.join(', ')}
        </p>
      )}

      {report.error_examples.length > 0 && (
        <p className="mt-2 text-xs text-red-400">
          Calculation error examples: {report.error_examples.join(', ')}
        </p>
      )}

      {incomplete && (
        <p className="mt-4 text-sm text-slate-300">
          Recalculate and save the original workbook in Excel,
          then upload it again before relying on the analysis.
        </p>
      )}

      <p className="mt-4 text-xs text-slate-500">
        Inspection reflects the uploaded workbook.
        Astergrid AI does not execute Excel formulas.
      </p>
    </section>
  )
}
