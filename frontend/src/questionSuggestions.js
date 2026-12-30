function normalize(name) {
  return String(name)
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .toLowerCase()
    .trim()
}

function isIdentifier(name) {
  const text = normalize(name)

  return /(^|\s)(id|identifier|code|sku|barcode|isbn|phone|mobile|postal|zip|pincode)(\s|$)/.test(text)
    || /^(customer|employee|student|patient|account|order|invoice|transaction|product)(id|number|no|code)$/.test(text.replace(/\s/g, ''))
}

function isAdditive(name) {
  const text = normalize(name)

  if (/\b(age|price|rate|ratio|percent|percentage|score|rating|average|unit|balance|latitude|longitude|year|month)\b/.test(text)) {
    return false
  }

  return /\b(revenue|sales|profit|quantity|units|cost|expenses|spending|amount|volume)\b/.test(text)
}

export function buildQuestionSuggestions(analysis) {
  if (!analysis) return []

  const details = new Map(
    (analysis.column_details || []).map(
      col => [col.name, col]
    )
  )

  function usable(name) {
    if (typeof name !== 'string') return false
    if (!name.trim() || name.length > 100) return false
    if (/[\r\n?!]/.test(name)) return false
    if (isIdentifier(name)) return false

    const info = details.get(name)

    return !info || (
      info.unique_values > 0 &&
      info.missing_percentage < 50
    )
  }

  const numeric = (analysis.numeric_columns || [])
    .filter(usable)

  const categorical = (analysis.categorical_columns || [])
    .filter(usable)
    .filter(name => {
      const info = details.get(name)
      return info &&
        info.unique_values >= 2 &&
        info.unique_values <= 50
    })

  const suggestions = [
    'How many rows are in the dataset?'
  ]

  const additive = numeric.find(isAdditive)
  const primary = additive || numeric[0]

  if (primary) {
    if (additive) {
      suggestions.push(`What is the total ${primary}?`)
    }

    suggestions.push(`What is the average ${primary}?`)
    suggestions.push(`What is the highest ${primary}?`)
  }

  if (categorical.length) {
    suggestions.push(
      `How many distinct ${categorical[0]} values are there?`
    )

    const category = categorical[1] || categorical[0]

    suggestions.push(
      `Which ${category} value occurs most frequently?`
    )
  }

  const secondary = numeric.find(name => name !== primary)

  if (secondary) {
    suggestions.push(`What is the average ${secondary}?`)
  }

  return [...new Set(suggestions)].slice(0, 6)
}
