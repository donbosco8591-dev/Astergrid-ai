
export default function ExcelImportSummary({ dataset }) {

  if (!dataset?.filename?.toLowerCase().endsWith('.xlsx')) {
    return null
  }

  const blank = dataset.blank_row_report
  const identifiers = dataset.identifier_report

  const metrics = [
    ['Records imported', blank?.retained_records],
    ['Header row', dataset.header_row],
    ['Blank rows removed', blank?.removed_blank_rows],
    ['Identifiers restored', identifiers?.restored_cells]
  ]

  return (
    <section className="rounded-2xl border border-slate-700 bg-[#101827] p-5">

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-lg font-semibold">
            Excel Import Summary
          </h3>

          <p className="mt-1 break-all text-xs text-slate-400">
            {dataset.filename}
            {dataset.sheet_name && ' · ' + dataset.sheet_name}
          </p>
        </div>

        <span className="rounded-lg border border-emerald-500/20
          bg-emerald-500/10 px-3 py-2 text-xs text-emerald-400">
          Original workbook preserved
        </span>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metrics.map(([label, value]) => (
          <div key={label} className="rounded-xl bg-slate-900 p-4">
            <p className="text-xs text-slate-400">{label}</p>
            <p className="mt-2 text-2xl font-bold">
              {value == null ? '—' : value.toLocaleString()}
            </p>
          </div>
        ))}
      </div>

      {blank?.removed_blank_rows > 0 && (
        <p className="mt-3 text-sm text-slate-300">
          Empty worksheet rows were excluded from analysis.
        </p>
      )}

      {identifiers?.restored_cells > 0 && (
        <p className="mt-2 break-words text-sm text-emerald-400">
          Leading zeros restored in:
          {' ' + identifiers.restored_columns.join(', ')}
        </p>
      )}

      {(!blank || !identifiers) && (
        <p className="mt-3 text-xs text-slate-400">
          Some import statistics are unavailable for this saved
          workbook. Re-upload the original file to use the latest
          Excel import features.
        </p>
      )}

      <p className="mt-3 text-xs text-slate-500">
        Import adjustments affect the analytical view,
        not the original Excel file.
      </p>

    </section>
  )
}
