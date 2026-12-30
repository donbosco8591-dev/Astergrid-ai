const API_BASE_URL = "http://127.0.0.1:8000";


// Common response handler
async function handleResponse(response) {

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed."
    );
  }

  return data;
}


// Check backend connection
export async function checkBackend() {

  const response = await fetch(
    `${API_BASE_URL}/api/health`
  );

  return handleResponse(response);
}


// Upload and analyze dataset
async function submitWorkbook(file, sheetName = null, headerRow = null) {

  if (!file) {
    throw new Error("Please select a dataset.");
  }

  const formData = new FormData();

  formData.append("file", file);
  if (sheetName !== null) formData.append("sheet_name", sheetName);
  if (headerRow !== null) formData.append("header_row", String(headerRow));

  const response = await fetch(
    `${API_BASE_URL}/api/dataset/upload`,
    {
      method: "POST",
      body: formData
    }
  );

  return handleResponse(response);
}


// Get saved dataset history
export async function getSavedDatasets() {

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/datasets`,
      { signal: controller.signal }
    );

    return await handleResponse(response);
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("Dataset history request timed out.");
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}


// Load a saved dataset
export async function loadSavedDataset(datasetId) {

  const response = await fetch(
    `${API_BASE_URL}/api/dataset/${encodeURIComponent(datasetId)}`
  );

  return handleResponse(response);
}
export async function getCleaningInformation(datasetId) {
  const response = await fetch(
    `${API_BASE_URL}/api/dataset/${encodeURIComponent(datasetId)}/cleaning`
  );

  return handleResponse(response);
}

export async function applyCleaning(datasetId, options) {
  const response = await fetch(
    `${API_BASE_URL}/api/dataset/${encodeURIComponent(datasetId)}/clean`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(options),
    }
  );

  return handleResponse(response);
}

export function getDatasetDownloadUrl(datasetId) {
  return `${API_BASE_URL}/api/dataset/${encodeURIComponent(datasetId)}/download`;
}

function chooseWorksheet(sheets, fileName) {
  return new Promise((resolve, reject) => {
    const dialog = document.createElement('dialog')
    dialog.style.cssText = 'width:min(92vw,440px);max-height:85vh;overflow:auto;margin:auto;border-radius:18px;border:1px solid #536078;background:#101827;color:#f1f5f9;padding:24px;box-shadow:0 20px 80px #0006;color-scheme:dark'
    dialog.setAttribute('aria-label', 'Choose worksheet')
    const add = (tag, text, css) => {
      const el = document.createElement(tag)
      el.textContent = text
      el.style.cssText = css
      dialog.appendChild(el)
      return el
    }
    add('h3', 'Choose a worksheet', 'font-size:21px;font-weight:700')
    add('p', fileName, 'overflow-wrap:anywhere;color:#c4b5fd;margin:6px 0 14px')
    const select = add('select', '', 'width:100%;padding:12px;background:#1e293b;border:1px solid #64748b;border-radius:10px')
    select.setAttribute('aria-label', 'Worksheet')
    select.add(new Option('Select a worksheet', ''))
    for (const name of sheets) select.add(new Option(name, name))
    add('p', 'Only this sheet will be analyzed. The full workbook will be stored locally.', 'margin:14px 0 20px;font-size:14px;color:#cbd5e1')
    const css = 'padding:10px 15px;border-radius:9px;cursor:pointer;font-weight:600;'
    const cancel = add('button', 'Cancel', css + 'border:1px solid #64748b;margin-right:10px')
    const confirm = add('button', 'Analyze sheet', css + 'background:#6d28d9;color:white')
    cancel.type = confirm.type = 'button'
    const refresh = () => {
      confirm.disabled = !select.value
      confirm.style.opacity = confirm.disabled ? '0.5' : '1'
    }
    select.onchange = refresh
    refresh()
    cancel.onclick = () => dialog.close('cancel')
    confirm.onclick = () => dialog.close('ok')
    dialog.onclose = () => {
      const selected = dialog.returnValue === 'ok' ? select.value : null
      dialog.remove()
      resolve(selected)
    }
    document.body.appendChild(dialog)
    try {
      dialog.showModal()
      select.focus()
    } catch (error) {
      dialog.remove()
      reject(error)
    }
  })
}


function chooseHeader(result, fileName) {
  return new Promise((resolve, reject) => {
    const dialog = document.createElement('dialog')
    dialog.style.cssText = 'width:min(94vw,850px);max-height:88vh;max-height:88dvh;overflow:hidden;margin:auto;border-radius:18px;border:1px solid #536078;background:#101827;color:#f1f5f9;padding:0;box-sizing:border-box;box-shadow:0 20px 80px #0006;color-scheme:dark'
    dialog.setAttribute('aria-label', 'Confirm Excel header')

    const add = (tag, text, css, parent = dialog) => {
      const el = document.createElement(tag)
      el.textContent = text
      el.style.cssText = css
      parent.appendChild(el)
      return el
    }

    const layout = add('div', '',
        'display:flex;flex-direction:column;max-height:88vh;max-height:88dvh;min-height:0')

    const body = add('div', '',
        'padding:20px;overflow:auto;min-height:0;flex:1 1 auto',
        layout)

    const recommendation = result.recommendation
    const rows = result.preview
    const recommended = recommendation.recommended_header_row

    add('h3', 'Confirm column headers',
        'font-size:22px;font-weight:700', body)

    add('p', fileName + ' | ' + result.sheet_name,
        'color:#c4b5fd;margin:8px 0;overflow-wrap:anywhere', body)

    add('p', 'Select the row containing your column names. Rows above it will not be analyzed.',
        'color:#cbd5e1;margin:12px 0;font-size:14px', body)

    add('p', 'Recommended header: Row ' + recommended,
        'color:#86efac;font-weight:600;margin:12px 0', body)

    for (const warning of recommendation.warnings) {
      add('p', warning,
          'color:#fbbf24;font-size:13px;margin:5px 0', body)
    }

    const select = add('select', '',
        'width:100%;padding:12px;background:#1e293b;border:1px solid #64748b;border-radius:10px;margin:14px 0', body)

    select.setAttribute('aria-label', 'Header row')

    for (let i = 0; i < rows.length - 1; i++) {
      const populated = rows[i].some(
        value => value !== null && String(value).trim() !== ''
      )

      const option = new Option(
        'Row ' + (i + 1) +
        (i + 1 === recommended ? ' (Recommended)' : ''),
        String(i + 1)
      )

      option.disabled = !populated
      select.add(option)
    }

    select.value = String(recommended)

    const wrapper = add('div', '',
        'overflow:auto;max-height:320px;border:1px solid #475569;border-radius:10px;margin-bottom:14px', body)

    const table = add('table', '',
        'width:100%;border-collapse:collapse;font-size:13px',
        wrapper)

    const renderedRows = []

    rows.forEach((values, index) => {
      const tr = add('tr', '', '', table)
      renderedRows.push(tr)

      add('th', String(index + 1),
          'padding:10px;border-bottom:1px solid #334155;color:#c4b5fd;text-align:left',
          tr)

      values.forEach(value => {
        add('td', value === null ? '' : String(value),
            'padding:10px;border:1px solid #334155;white-space:nowrap',
            tr)
      })
    })

    add('p', 'Preview shows up to 30 rows and 20 columns. Duplicate or blank column names may be renamed automatically.',
        'font-size:12px;color:#94a3b8;margin:10px 0', body)

    const buttons = add('div', '',
        'display:flex;flex-wrap:wrap;justify-content:flex-end;gap:10px;padding:14px 20px;border-top:1px solid #334155;background:#101827;flex-shrink:0',
        layout)

    const css = 'padding:11px 16px;border-radius:9px;font-weight:600;cursor:pointer;'

    const cancel = add('button', 'Cancel',
        css + 'border:1px solid #64748b', buttons)

    const confirm = add('button', 'Confirm & Analyze',
        css + 'background:#6d28d9;color:white', buttons)

    cancel.type = confirm.type = 'button'

    const refresh = () => {
      const selected = Number(select.value)

      renderedRows.forEach((row, index) => {
        row.style.background = index + 1 === selected
          ? '#4c1d95' : 'transparent'
        row.style.opacity = index + 1 < selected
          ? '0.45' : '1'
      })

      confirm.disabled = !select.value
      confirm.style.opacity = confirm.disabled ? '0.5' : '1'
    }

    select.onchange = refresh
    refresh()

    cancel.onclick = () => dialog.close('cancel')
    confirm.onclick = () => dialog.close('ok')

    dialog.onclose = () => {
      const selected = dialog.returnValue === 'ok'
        ? Number(select.value) : null
      dialog.remove()
      resolve(selected)
    }

    document.body.appendChild(dialog)

    try {
      dialog.showModal()
      select.focus()
    } catch (error) {
      dialog.remove()
      reject(error)
    }
  })
}

export async function uploadDataset(file) {
  let result = await submitWorkbook(file)

  if (result?.status === 'select_worksheet') {
    const sheet = await chooseWorksheet(result.worksheets, file.name)

    if (!sheet) {
      throw new Error('Upload cancelled. No dataset was saved.')
    }

    result = await submitWorkbook(file, sheet)
  }

  if (result?.status === 'select_header') {
    const header = await chooseHeader(result, file.name)

    if (header === null) {
      throw new Error('Upload cancelled. No dataset was saved.')
    }

    result = await submitWorkbook(file, result.sheet_name, header)
  }

  if (result?.status !== 'success') {
    throw new Error('Unable to complete dataset selection. Please try again.')
  }

  return result
}
